#!/usr/bin/env python3
"""Generate a synthetic dataset that mimics the schema of the Olist Brazilian
e-commerce dataset (orders, order_items, customers, sellers).

It lets the whole pipeline run end-to-end without downloading anything.
The data contains realistic "signals" (late-delivery bias by seller, state and
season) plus a few deliberately dirty rows (duplicates, missing delivery dates)
so the data-quality tests have something to find.
"""
import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# state -> share of customers / sellers
STATE_WEIGHTS = {
    "SP": 0.40, "RJ": 0.13, "MG": 0.12, "RS": 0.06, "PR": 0.06, "SC": 0.04,
    "BA": 0.04, "DF": 0.03, "GO": 0.03, "ES": 0.03, "PE": 0.02, "CE": 0.02,
    "PA": 0.01, "AM": 0.01,
}
# extra transit days: states far from the main logistics hub (SP) are slower
STATE_EXTRA_DAYS = {
    "SP": 0, "RJ": 2, "MG": 2, "RS": 4, "PR": 2, "SC": 3, "BA": 6, "DF": 4,
    "GO": 4, "ES": 3, "PE": 8, "CE": 9, "PA": 12, "AM": 15,
}
FMT = "%Y-%m-%d %H:%M:%S"


def hex_id(rng: random.Random) -> str:
    return f"{rng.getrandbits(128):032x}"


def fmt(dt):
    return dt.strftime(FMT) if dt else ""


def weighted_state(rng: random.Random) -> str:
    return rng.choices(list(STATE_WEIGHTS), weights=list(STATE_WEIGHTS.values()))[0]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--orders", type=int, default=20000)
    ap.add_argument("--sellers", type=int, default=300)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # ---- sellers (each has its own "lateness bias") -------------------------
    sellers = []
    for _ in range(args.sellers):
        state = weighted_state(rng)
        bias = rng.betavariate(2, 12)          # mean ~0.14
        if rng.random() < 0.05:                # a few really bad sellers
            bias += 0.35
        sellers.append((hex_id(rng), f"{rng.randint(1000, 99999):05d}", f"city_{state.lower()}", state, bias))

    # ---- orders / items / customers ----------------------------------------
    start = datetime(2017, 1, 1)
    span = (datetime(2018, 8, 31) - start).total_seconds()
    unique_people = [hex_id(rng) for _ in range(max(1, int(args.orders * 0.95)))]

    orders, items, customers = [], [], []
    for _ in range(args.orders):
        order_id, customer_id = hex_id(rng), hex_id(rng)
        c_state = weighted_state(rng)
        customers.append((customer_id, rng.choice(unique_people), f"{rng.randint(1000, 99999):05d}", f"city_{c_state.lower()}", c_state))

        purchase = start + timedelta(seconds=span * rng.triangular(0.0, 1.0, 0.85))
        r = rng.random()
        status = ("delivered" if r < 0.965 else "canceled" if r < 0.977 else
                  "shipped" if r < 0.987 else "processing" if r < 0.995 else "unavailable")

        approved = purchase + timedelta(minutes=rng.randint(5, 1500)) if status != "unavailable" else None
        carrier = approved + timedelta(days=rng.randint(1, 3)) if approved and status in ("delivered", "shipped") else None

        # primary seller drives lateness
        primary = rng.choice(sellers)
        estimate_days = 14 + STATE_EXTRA_DAYS[c_state] * 1.5 + rng.randint(4, 10)
        estimated = purchase + timedelta(days=estimate_days)
        late_prob = 0.04 + primary[4] + STATE_EXTRA_DAYS[c_state] * 0.006
        if purchase.month in (11, 12):         # seasonal peak (Black Friday / Christmas)
            late_prob += 0.08
        if rng.random() < late_prob:
            actual_days = estimate_days + rng.uniform(1, 12)
        else:
            actual_days = estimate_days - rng.uniform(3, 10)
        delivered = None
        if status == "delivered" and carrier:
            delivered = max(purchase + timedelta(days=actual_days), carrier + timedelta(days=1))
            if rng.random() < 0.003:           # dirty data: delivered but no date
                delivered = None

        orders.append((order_id, customer_id, status, purchase, approved, carrier, delivered, estimated))

        # items
        for n in range(1, rng.choices([1, 2, 3], weights=[0.85, 0.11, 0.04])[0] + 1):
            seller = primary if n == 1 else rng.choice(sellers)
            price = round(min(rng.lognormvariate(4.2, 0.8), 2000), 2)
            freight = round(5 + rng.random() * 10 + STATE_EXTRA_DAYS[c_state] * 0.9, 2)
            limit = (approved or purchase) + timedelta(days=3)
            items.append((order_id, n, hex_id(rng), seller[0], limit, price, freight))

    # dirty data: ~0.5% duplicated order rows
    for row in rng.sample(orders, k=max(1, len(orders) // 200)):
        orders.append(row)

    def write(name, header, rows, conv):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            for row in rows:
                w.writerow([conv(v) for v in row])
        print(f"wrote {out / name} ({len(rows)} rows)")

    conv = lambda v: fmt(v) if isinstance(v, datetime) else ("" if v is None else v)
    write("olist_orders_dataset.csv",
          ["order_id", "customer_id", "order_status", "order_purchase_timestamp", "order_approved_at",
           "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"],
          orders, conv)
    write("olist_order_items_dataset.csv",
          ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"],
          items, conv)
    write("olist_customers_dataset.csv",
          ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
          customers, conv)
    write("olist_sellers_dataset.csv",
          ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"],
          [s[:4] for s in sellers], conv)


if __name__ == "__main__":
    main()
