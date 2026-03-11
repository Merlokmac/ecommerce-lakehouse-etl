from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .utils import load_config, resolve_path


@dataclass
class QualityResult:
    null_ratio_customer_email: float
    duplicate_order_ratio: float
    missing_product_fk_count: int
    passed: bool


def run_quality_checks() -> QualityResult:
    config = load_config()
    quality_cfg = config["quality"]
    silver_root = resolve_path(config["paths"]["silver"])

    orders = pd.read_parquet(silver_root / "orders_clean.parquet")
    products = pd.read_parquet(silver_root / "products_current.parquet")

    if len(orders) == 0:
        raise ValueError("Silver orders rỗng, không thể kiểm tra chất lượng.")

    null_ratio_customer_email = float(orders["customer_email"].isna().mean())
    duplicate_order_ratio = float(orders["order_id"].duplicated().mean())
    missing_product_fk_count = int((~orders["product_id"].isin(products["product_id"])).sum())

    passed = (
        null_ratio_customer_email <= quality_cfg["max_null_ratio_customer_email"]
        and duplicate_order_ratio <= quality_cfg["max_duplicate_order_ratio"]
        and (
            not quality_cfg["fail_on_referential_errors"]
            or missing_product_fk_count == 0
        )
    )

    result = QualityResult(
        null_ratio_customer_email=null_ratio_customer_email,
        duplicate_order_ratio=duplicate_order_ratio,
        missing_product_fk_count=missing_product_fk_count,
        passed=passed,
    )

    if not result.passed:
        raise ValueError(
            "Data quality check failed: "
            f"null_ratio_customer_email={result.null_ratio_customer_email:.4f}, "
            f"duplicate_order_ratio={result.duplicate_order_ratio:.4f}, "
            f"missing_product_fk_count={result.missing_product_fk_count}"
        )
    return result