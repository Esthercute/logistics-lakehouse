import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([sys.executable, *map(str, args)], check=True, cwd=ROOT)


def test_synthetic_to_bronze(tmp_path):
    raw, bronze = tmp_path / "raw", tmp_path / "bronze"
    run("scripts/generate_synthetic.py", "--orders", "500", "--sellers", "20", "--out", raw)
    run("scripts/ingest_bronze.py", "--raw", raw, "--out", bronze)

    con = duckdb.connect()
    orders = f"read_parquet('{bronze / 'orders.parquet'}')"
    n = con.execute(f"select count(*) from {orders}").fetchone()[0]
    assert n >= 500  # 500 orders + a few intentional duplicates

    cols = {r[0] for r in con.execute(f"describe select * from {orders}").fetchall()}
    assert {"order_id", "order_status", "_ingested_at", "_source_file"} <= cols

    distinct = con.execute(f"select count(distinct order_id) from {orders}").fetchone()[0]
    assert distinct == 500  # duplicates exist in bronze, to be removed in silver
