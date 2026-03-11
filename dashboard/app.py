from __future__ import annotations

import importlib
from pathlib import Path

import duckdb
import pandas as pd

streamlit_spec = importlib.util.find_spec("streamlit")
if streamlit_spec is None:
    raise ModuleNotFoundError("streamlit chưa được cài. Chạy: /usr/bin/python3 -m pip install -r requirements.txt")

st = importlib.import_module("streamlit")


def warehouse_path() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "gold" / "warehouse.duckdb"


def read_table(query: str) -> pd.DataFrame:
    db_path = warehouse_path()
    if not db_path.exists():
        return pd.DataFrame()
    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        try:
            return conn.execute(query).fetchdf()
        except Exception:
            return pd.DataFrame()
    finally:
        conn.close()


st.set_page_config(page_title="E-commerce Lakehouse BI", layout="wide")
st.title("E-commerce Lakehouse Dashboard")

db_path = warehouse_path()
if not db_path.exists():
    st.warning("Chưa có warehouse.duckdb. Hãy chạy pipeline trước: python run_pipeline.py all")
    st.stop()

daily_kpi = read_table(
    """
    SELECT order_date, total_orders, revenue, aov, active_customers
    FROM vw_daily_kpis
    ORDER BY order_date
    """
)

top_products = read_table(
    """
    SELECT
        p.product_name,
        p.category,
        COUNT(*) AS total_orders,
        SUM(f.order_amount) AS revenue
    FROM fact_orders f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.product_name, p.category
    ORDER BY revenue DESC
    LIMIT 10
    """
)

etl_runs = read_table(
    """
    SELECT run_id, phase, status, started_at, duration_seconds, row_count, error_message
    FROM etl_run_log
    ORDER BY started_at DESC
    LIMIT 30
    """
)

st.subheader("Daily KPI")
if daily_kpi.empty:
    st.info("Chưa có dữ liệu KPI")
else:
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Latest Revenue", f"{daily_kpi['revenue'].iloc[-1]:,.2f}")
    metric_col2.metric("Latest Orders", int(daily_kpi["total_orders"].iloc[-1]))
    metric_col3.metric("Latest Active Customers", int(daily_kpi["active_customers"].iloc[-1]))

    st.line_chart(daily_kpi.set_index("order_date")[["revenue", "total_orders", "active_customers"]])

st.subheader("Top Products")
if top_products.empty:
    st.info("Chưa có dữ liệu sản phẩm")
else:
    st.bar_chart(top_products.set_index("product_name")["revenue"])
    st.dataframe(top_products, use_container_width=True)

st.subheader("Pipeline Monitoring")
if etl_runs.empty:
    st.info("Chưa có log ETL")
else:
    st.dataframe(etl_runs, use_container_width=True)