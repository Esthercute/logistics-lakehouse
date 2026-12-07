#!/usr/bin/env python3
"""Bronze layer: load raw CSV files as-is into Parquet.

Everything is kept as text (all_varchar) so no information is lost or silently
coerced. Two audit columns are added: _ingested_at and _source_file.
Typing and cleaning happen later, in the silver layer (dbt).
"""
import argparse
import sys
from pathlib import Path

import duckdb

TABLES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
}


def sql_path(p: Path) -> str:
    return str(p).replace("'", "''")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", default="data/raw", help="folder containing the CSV files")
    ap.add_argument("--out", default="data/bronze", help="folder for the Parquet output")
    args = ap.parse_args()

    raw, out = Path(args.raw), Path(args.out)
    missing = [f for f in TABLES.values() if not (raw / f).exists()]
    if missing:
        print(f"Missing files in {raw}/: {', '.join(missing)}")
        print("Run `make synthetic` to generate sample data, or copy the Olist CSVs there.")
        return 1

    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    for name, fname in TABLES.items():
        src, dst = raw / fname, out / f"{name}.parquet"
        con.execute(
            f"""
            COPY (
                SELECT *,
                       CAST(now() AS TIMESTAMP) AS _ingested_at,
                       '{fname}' AS _source_file
                FROM read_csv('{sql_path(src)}', header = true, all_varchar = true)
            ) TO '{sql_path(dst)}' (FORMAT PARQUET)
            """
        )
        n = con.execute(f"SELECT count(*) FROM read_parquet('{sql_path(dst)}')").fetchone()[0]
        print(f"bronze/{name}.parquet: {n} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
