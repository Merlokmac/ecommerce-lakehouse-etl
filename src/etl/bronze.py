from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .utils import load_config, load_state, now_utc_iso, resolve_path, save_state


def _ingest_csv_files(raw_dir: Path, bronze_dir: Path, processed: set[str]) -> list[str]:
    new_files = []
    for file_path in sorted(raw_dir.glob("*.csv")):
        if file_path.name in processed:
            continue
        frame = pd.read_csv(file_path)
        frame["source_file"] = file_path.name
        frame["ingested_at"] = now_utc_iso()
        frame.to_parquet(bronze_dir / f"{file_path.stem}.parquet", index=False)
        new_files.append(file_path.name)
    return new_files


def _ingest_json_files(raw_dir: Path, bronze_dir: Path, processed: set[str]) -> list[str]:
    new_files = []
    for file_path in sorted(raw_dir.glob("*.json")):
        if file_path.name in processed:
            continue
        with file_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        frame = pd.DataFrame(payload)
        frame["source_file"] = file_path.name
        frame["ingested_at"] = now_utc_iso()
        frame.to_parquet(bronze_dir / f"{file_path.stem}.parquet", index=False)
        new_files.append(file_path.name)
    return new_files


def _ingest_jsonl_files(raw_dir: Path, bronze_dir: Path, processed: set[str]) -> list[str]:
    new_files = []
    for file_path in sorted(raw_dir.glob("*.jsonl")):
        if file_path.name in processed:
            continue
        frame = pd.read_json(file_path, lines=True)
        frame["source_file"] = file_path.name
        frame["ingested_at"] = now_utc_iso()
        frame.to_parquet(bronze_dir / f"{file_path.stem}.parquet", index=False)
        new_files.append(file_path.name)
    return new_files


def run_bronze_ingestion() -> dict[str, int]:
    config = load_config()

    raw_orders = resolve_path(config["paths"]["raw_orders"])
    raw_clickstream = resolve_path(config["paths"]["raw_clickstream"])
    raw_products = resolve_path(config["paths"]["raw_products"])

    bronze_root = resolve_path(config["paths"]["bronze"])
    bronze_orders = bronze_root / "orders"
    bronze_clickstream = bronze_root / "clickstream"
    bronze_products = bronze_root / "products"

    bronze_orders.mkdir(parents=True, exist_ok=True)
    bronze_clickstream.mkdir(parents=True, exist_ok=True)
    bronze_products.mkdir(parents=True, exist_ok=True)

    state_dir = resolve_path(config["paths"]["state"])
    state_path = state_dir / "bronze_state.json"
    state = load_state(state_path)

    processed_orders = set(state.get("orders", []))
    processed_clickstream = set(state.get("clickstream", []))
    processed_products = set(state.get("products", []))

    new_orders = _ingest_csv_files(raw_orders, bronze_orders, processed_orders)
    new_clickstream = _ingest_jsonl_files(raw_clickstream, bronze_clickstream, processed_clickstream)
    new_products = _ingest_json_files(raw_products, bronze_products, processed_products)

    state["orders"] = sorted(processed_orders.union(new_orders))
    state["clickstream"] = sorted(processed_clickstream.union(new_clickstream))
    state["products"] = sorted(processed_products.union(new_products))
    state["updated_at"] = now_utc_iso()
    save_state(state_path, state)

    return {
        "new_orders_files": len(new_orders),
        "new_clickstream_files": len(new_clickstream),
        "new_products_files": len(new_products),
    }