from __future__ import annotations

from pathlib import Path

import duckdb

from .utils import load_config, resolve_path


def _warehouse_path() -> Path:
    config = load_config()
    gold_root = resolve_path(config["paths"]["gold"])
    return gold_root / "warehouse.duckdb"


def build_gold_mart() -> dict[str, int]:
    config = load_config()
    silver_root = resolve_path(config["paths"]["silver"])
    warehouse = _warehouse_path()

    conn = duckdb.connect(str(warehouse))
    try:
        conn.execute(
            f"""
            CREATE OR REPLACE TABLE silver_orders AS
            SELECT * FROM read_parquet('{silver_root / "orders_clean.parquet"}');

            CREATE OR REPLACE TABLE silver_products AS
            SELECT * FROM read_parquet('{silver_root / "products_current.parquet"}');
            """
        )

        conn.execute(
            """
            CREATE OR REPLACE TABLE dim_customer AS
            SELECT DISTINCT
                customer_id,
                customer_email
            FROM silver_orders;
            """
        )

        conn.execute(
            """
            CREATE OR REPLACE TABLE dim_product AS
            SELECT DISTINCT
                product_id,
                product_name,
                category,
                base_price,
                is_active
            FROM silver_products;
            """
        )

        conn.execute(
            """
            CREATE OR REPLACE TABLE dim_date AS
            SELECT DISTINCT
                CAST(created_at AS DATE) AS date_key,
                EXTRACT(YEAR FROM created_at) AS year,
                EXTRACT(MONTH FROM created_at) AS month,
                EXTRACT(DAY FROM created_at) AS day,
                STRFTIME(created_at, '%w') AS day_of_week
            FROM silver_orders;
            """
        )

        conn.execute(
            """
            CREATE OR REPLACE TABLE fact_orders AS
            SELECT
                order_id,
                customer_id,
                product_id,
                CAST(created_at AS DATE) AS order_date,
                quantity,
                unit_price,
                order_amount,
                status
            FROM silver_orders;
            """
        )

        conn.execute(
            """
            CREATE OR REPLACE VIEW vw_daily_kpis AS
            SELECT
                order_date,
                COUNT(*) AS total_orders,
                SUM(order_amount) AS revenue,
                AVG(order_amount) AS aov,
                COUNT(DISTINCT customer_id) AS active_customers
            FROM fact_orders
            GROUP BY order_date
            ORDER BY order_date DESC;
            """
        )

        result = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM fact_orders) AS fact_orders,
                (SELECT COUNT(*) FROM dim_customer) AS dim_customer,
                (SELECT COUNT(*) FROM dim_product) AS dim_product,
                (SELECT COUNT(*) FROM dim_date) AS dim_date
            """
        ).fetchone()

        return {
            "fact_orders": int(result[0]),
            "dim_customer": int(result[1]),
            "dim_product": int(result[2]),
            "dim_date": int(result[3]),
        }
    finally:
        conn.close()


def query_daily_kpis(limit: int = 10) -> list[tuple]:
    warehouse = _warehouse_path()
    conn = duckdb.connect(str(warehouse), read_only=True)
    try:
        return conn.execute(
            """
            SELECT order_date, total_orders, ROUND(revenue, 2), ROUND(aov, 2), active_customers
            FROM vw_daily_kpis
            LIMIT ?
            """,
            [limit],
        ).fetchall()
    finally:
        conn.close()