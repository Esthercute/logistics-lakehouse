# Logistics Lakehouse

A miniature **lakehouse pipeline** for logistics data: raw CSV → Parquet → typed and
tested tables → delivery KPIs and a dashboard. It runs on a laptop with no
infrastructure (DuckDB + dbt), yet follows the same medallion pattern used on
Databricks/Snowflake/BigQuery.

## Architecture

```mermaid
flowchart LR
    A[Raw CSV<br/>Olist e-commerce] --> B[Bronze<br/>Parquet, raw text<br/>+ audit columns]
    B --> C[Silver · dbt<br/>typed, deduplicated]
    C --> D[Gold · dbt<br/>fact + KPI marts]
    D --> E[Streamlit dashboard]
    C -. dbt tests .-> F[Data quality checks]
    D -. dbt tests .-> F
```

| Layer | What happens | Where |
|---|---|---|
| Bronze | CSV stored as-is in Parquet (all text) with `_ingested_at`, `_source_file` | `scripts/ingest_bronze.py` |
| Silver | Type casting, trimming, de-duplication, surrogate keys | `dbt_project/models/silver/` |
| Gold | `fct_orders_delivery` + monthly / state / seller KPI marts | `dbt_project/models/gold/` |
| Quality | Uniqueness, not-null, referential and business-rule tests | `models/schema.yml`, `dbt_project/tests/` |
| Serving | Streamlit dashboard over the gold tables | `dashboard/app.py` |

## KPIs

- On-time delivery rate, average lead time, average delay when late
- Freight cost as a share of item value
- Late-delivery rate by customer state and by seller
- Data-quality indicators (delivered orders without a date, negative lead times, orphan items)

## Quick start (Ubuntu / Linux / macOS)

```bash
make setup      # create .venv and install dependencies
make demo       # synthetic data -> bronze -> silver/gold + dbt tests
make dashboard  # open http://localhost:8501
make test       # unit tests
```

### Using the real Olist dataset

Download the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
and copy these four files into `data/raw/`:

`olist_orders_dataset.csv`, `olist_order_items_dataset.csv`,
`olist_customers_dataset.csv`, `olist_sellers_dataset.csv`

```bash
make all        # bronze -> silver/gold + dbt tests
make dashboard
```

## Design decisions

- **DuckDB + Parquet** instead of a cluster: same SQL and layering concepts, zero ops.
- **Bronze keeps everything as text** so ingestion never fails or silently coerces bad values; typing is done once, in silver, with `try_cast`.
- **dbt** for versioned, tested, documented transformations.
- **Warnings vs errors:** structural tests (unique, not-null) fail the build; business-rule checks warn, so data issues are surfaced without blocking the pipeline.
- **Makefile** as a minimal orchestrator; the next step would be Dagster/Airflow for scheduling.

## Key findings

1. **Overall delivery is healthy, with a dip in peak season.** Of 96,470 delivered
   orders, 91.9% arrived on or before the estimated date and the average lead time
   was 12.5 days. Lead time rose to about 15–17 days and on-time rate fell to roughly
   80–86% around late 2017 and early 2018, consistent with peak-season demand. The
   apparent improvement in the final months is likely an artefact of excluding
   orders that have not yet been delivered.
2. **Late deliveries concentrate in Brazil's Northeast.** The six states with the
   highest late-delivery rate (AL, MA, PI, CE, SE, BA) are all in the Northeast,
   at 14%–24% versus roughly 8% overall. Their average lead time is 19–25 days,
   close to double the national average, and freight takes a larger share of item value.
3. **Rio de Janeiro is the biggest absolute problem.** With 12,350 orders and a 13.5%
   late rate, RJ accounts for roughly 1,660 late orders, far more than the
   small high-rate states combined. Its late rate is more than double that of SP and MG.
4. **Late frequency and late severity are different problems.** AL has the highest late
   rate (23.9%) but its late orders are about 8.5 days past due on average, while SE
   (15.2%) is late by about 16.2 days. Lead time alone does not explain lateness:
   PA (23.7 days) and AL (24.5 days) have similar lead times but late rates of
   12.4% and 23.9%, which suggests promised delivery dates are tighter in some states.
   This hypothesis can be tested by comparing promised days by state.
5. **Data quality is high, with a few edge cases.** The pipeline flagged 8 orders
   marked "delivered" without a delivery date, and found no negative lead times or
   orphan order items.

**Limitations.** Lateness is attributed at order level, so in multi-seller orders
every seller shares the delay. Months with fewer than 100 orders are excluded from
trend charts. Small states have few orders, so their rates are noisy.

## Roadmap

- [ ] Incremental models and partitioned Parquet
- [ ] Orchestration with Dagster
- [ ] Delay prediction model on top of the gold fact table
- [ ] Add products and payments tables
