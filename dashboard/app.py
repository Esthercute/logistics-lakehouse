"""Streamlit dashboard on top of the gold layer (read-only DuckDB)."""
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

DB = Path(__file__).resolve().parents[1] / "data" / "warehouse.duckdb"

st.set_page_config(page_title="Logistics Lakehouse", page_icon="🚚", layout="wide")
st.title("🚚 Logistics Lakehouse – Delivery Performance")
st.caption("Bronze (raw Parquet) → Silver (typed, deduplicated) → Gold (KPIs) · DuckDB + dbt")

if not DB.exists():
    st.error("Warehouse not found. Run `make demo` (synthetic data) or `make all` first.")
    st.stop()


@st.cache_data(ttl=60)
def query(sql: str) -> pd.DataFrame:
    con = duckdb.connect(str(DB), read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()


# ---- headline KPIs -----------------------------------------------------------
k = query(
    """
    select count(*) as orders,
           avg(case when is_late then 0.0 else 1.0 end) as on_time_rate,
           avg(lead_time_days) as avg_lead_time,
           avg(freight_ratio) as avg_freight_ratio
    from fct_orders_delivery
    """
).iloc[0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivered orders", f"{int(k.orders):,}")
c2.metric("On-time rate", f"{k.on_time_rate:.1%}")
c3.metric("Avg lead time (days)", f"{k.avg_lead_time:.1f}")
c4.metric("Freight / item value", f"{k.avg_freight_ratio:.1%}")

# ---- trend -------------------------------------------------------------------
st.subheader("Monthly trend")
m = query("select * from mart_monthly_kpis where orders >= 100 order by purchase_month")
m["purchase_month"] = pd.to_datetime(m["purchase_month"])
left, right = st.columns(2)
left.markdown("**On-time delivery rate**")
left.line_chart(m.set_index("purchase_month")["on_time_rate"])
right.markdown("**Average lead time (days)**")
right.line_chart(m.set_index("purchase_month")["avg_lead_time_days"])

# ---- states ------------------------------------------------------------------
st.subheader("Late-delivery rate by customer state")
s = query("select * from mart_state_performance order by late_rate desc")
st.bar_chart(s.set_index("customer_state")["late_rate"])
with st.expander("State table"):
    st.dataframe(s, use_container_width=True)

# ---- sellers -----------------------------------------------------------------
st.subheader("Seller scorecard")
min_orders = st.slider("Minimum orders per seller", 5, 200, 30)
sellers = query("select * from mart_seller_performance")
worst = (
    sellers[sellers["orders"] >= min_orders]
    .sort_values("late_rate", ascending=False)
    .head(20)
)
st.dataframe(
    worst.style.format({"late_rate": "{:.1%}", "avg_lead_time_days": "{:.1f}",
                        "revenue": "{:,.0f}", "freight": "{:,.0f}"}),
    use_container_width=True,
)

# ---- data quality ------------------------------------------------------------
with st.expander("Data quality checks"):
    dq = query(
        """
        select
          (select count(*) from stg_orders where order_status = 'delivered' and delivered_at is null)
              as delivered_without_date,
          (select count(*) from fct_orders_delivery where lead_time_days < 0)
              as negative_lead_time,
          (select count(*) from stg_order_items i
             left join stg_orders o using (order_id) where o.order_id is null)
              as items_without_order
        """
    )
    st.dataframe(dq, use_container_width=True)
    st.caption("The same checks run as dbt tests (`make transform`).")
