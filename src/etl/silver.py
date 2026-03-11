from __future__ import annotations

from pathlib import Path

import pandas as pd

from .utils import load_config, resolve_path


def _read_parquet_folder(folder: Path) -> pd.DataFrame:
    files = sorted(folder.glob("*.parquet"))
    if not files:
        return pd.DataFrame()
    frames = [pd.read_parquet(file) for file in files]
    return pd.concat(frames, ignore_index=True)


def run_silver_transform() -> dict[str, int]:
    config = load_config()
    bronze_root = resolve_path(config["paths"]["bronze"])
    silver_root = resolve_path(config["paths"]["silver"])

    bronze_orders_dir = bronze_root / "orders"
    bronze_clickstream_dir = bronze_root / "clickstream"
    bronze_products_dir = bronze_root / "products"

    orders = _read_parquet_folder(bronze_orders_dir)
    clickstream = _read_parquet_folder(bronze_clickstream_dir)
    products = _read_parquet_folder(bronze_products_dir)

    if orders.empty or products.empty:
        raise ValueError("Bronze orders/products đang rỗng. Hãy chạy generate + bronze trước.")

    orders["created_at"] = pd.to_datetime(orders["created_at"], errors="coerce", utc=True)
    orders["updated_at"] = pd.to_datetime(orders["updated_at"], errors="coerce", utc=True)
    orders["order_date"] = orders["created_at"].dt.date.astype("string")
    orders["quantity"] = pd.to_numeric(orders["quantity"], errors="coerce").fillna(0).astype(int)
    orders["unit_price"] = pd.to_numeric(orders["unit_price"], errors="coerce")
    orders["order_amount"] = pd.to_numeric(orders["order_amount"], errors="coerce")

    orders = orders.sort_values("updated_at").drop_duplicates(subset=["order_id"], keep="last")

    products["updated_at"] = pd.to_datetime(products["updated_at"], errors="coerce", utc=True)
    products = products.sort_values("updated_at").drop_duplicates(subset=["product_id"], keep="last")

    valid_product_ids = set(products["product_id"].dropna().astype(int).tolist())
    orders = orders[orders["product_id"].isin(valid_product_ids)].copy()

    if not clickstream.empty:
        clickstream["event_time"] = pd.to_datetime(clickstream["event_time"], errors="coerce", utc=True)
        clickstream = clickstream.drop_duplicates(subset=["event_id"], keep="last")
        clickstream["event_date"] = clickstream["event_time"].dt.date.astype("string")

    silver_root.mkdir(parents=True, exist_ok=True)
    orders.to_parquet(silver_root / "orders_clean.parquet", index=False)
    products.to_parquet(silver_root / "products_current.parquet", index=False)
    clickstream.to_parquet(silver_root / "clickstream_clean.parquet", index=False)

    return {
        "orders_rows": len(orders),
        "products_rows": len(products),
        "clickstream_rows": len(clickstream),
    }