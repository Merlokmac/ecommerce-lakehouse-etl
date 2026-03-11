from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .utils import load_config, now_utc_iso, resolve_path


@dataclass
class GeneratorConfig:
    batch_id: int
    orders: int
    events: int
    seed: int


def _random_timestamp(days_back: int = 30) -> datetime:
    base = datetime.now(timezone.utc)
    delta = timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59),
    )
    return base - delta


def _generate_products(n_products: int = 50) -> list[dict]:
    categories = ["electronics", "fashion", "beauty", "home", "books"]
    products = []
    for product_id in range(1, n_products + 1):
        products.append(
            {
                "product_id": product_id,
                "product_name": f"product_{product_id}",
                "category": random.choice(categories),
                "base_price": round(random.uniform(5, 500), 2),
                "is_active": random.choice([True, True, True, False]),
                "updated_at": _random_timestamp(10).isoformat(),
            }
        )
    return products


def _generate_orders(batch_id: int, n_orders: int, products: list[dict]) -> pd.DataFrame:
    statuses = ["pending", "paid", "shipped", "cancelled"]
    product_ids = [product["product_id"] for product in products]

    rows = []
    for order_offset in range(n_orders):
        order_id = (batch_id * 1_000_000) + order_offset + 1
        customer_id = random.randint(1, max(200, n_orders // 2))
        product_id = random.choice(product_ids)
        quantity = random.randint(1, 5)
        unit_price = round(random.uniform(8, 550), 2)
        created_at = _random_timestamp(20)
        updated_at = created_at + timedelta(minutes=random.randint(0, 240))

        rows.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "customer_email": f"customer_{customer_id}@mail.com",
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "order_amount": round(quantity * unit_price, 2),
                "status": random.choices(statuses, weights=[1, 6, 4, 1])[0],
                "created_at": created_at.isoformat(),
                "updated_at": updated_at.isoformat(),
            }
        )

    frame = pd.DataFrame(rows)

    duplicate_size = max(1, n_orders // 100)
    duplicate_rows = frame.sample(n=duplicate_size, replace=False, random_state=batch_id).copy()
    duplicate_rows["updated_at"] = now_utc_iso()
    frame = pd.concat([frame, duplicate_rows], ignore_index=True)
    return frame


def _generate_clickstream(batch_id: int, n_events: int) -> list[dict]:
    event_types = ["page_view", "view_product", "add_to_cart", "purchase"]
    device_types = ["mobile", "desktop", "tablet"]

    records = []
    for index in range(n_events):
        session_id = f"s_{batch_id}_{random.randint(1, n_events // 3 + 5)}"
        customer_id = random.randint(1, max(200, n_events // 10))
        event_time = _random_timestamp(7).isoformat()
        records.append(
            {
                "event_id": f"evt_{batch_id}_{index + 1}",
                "session_id": session_id,
                "customer_id": customer_id,
                "event_type": random.choices(event_types, weights=[6, 5, 2, 1])[0],
                "device_type": random.choice(device_types),
                "event_time": event_time,
                "metadata": {"campaign": random.choice(["brand", "sale", "organic"])},
            }
        )
    return records


def generate_raw_data(batch_id: int, orders: int, events: int, seed: int = 42) -> dict[str, Path]:
    random.seed(seed + batch_id)
    config = load_config()

    raw_orders_dir = resolve_path(config["paths"]["raw_orders"])
    raw_clickstream_dir = resolve_path(config["paths"]["raw_clickstream"])
    raw_products_dir = resolve_path(config["paths"]["raw_products"])

    products = _generate_products()
    orders_frame = _generate_orders(batch_id=batch_id, n_orders=orders, products=products)
    clickstream_records = _generate_clickstream(batch_id=batch_id, n_events=events)

    products_path = raw_products_dir / f"products_batch_{batch_id}.json"
    orders_path = raw_orders_dir / f"orders_batch_{batch_id}.csv"
    clickstream_path = raw_clickstream_dir / f"clickstream_batch_{batch_id}.jsonl"

    with products_path.open("w", encoding="utf-8") as file:
        json.dump(products, file, ensure_ascii=False, indent=2)

    orders_frame.to_csv(orders_path, index=False)

    with clickstream_path.open("w", encoding="utf-8") as file:
        for row in clickstream_records:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "orders": orders_path,
        "clickstream": clickstream_path,
        "products": products_path,
    }