from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from .bronze import run_bronze_ingestion
from .generate_data import generate_raw_data
from .gold import build_gold_mart, query_daily_kpis
from .monitoring import log_phase_result, run_health_report
from .quality import run_quality_checks
from .silver import run_silver_transform


def phase_generate(batch_id: int, orders: int, events: int, seed: int) -> dict:
    return {"generated_files": generate_raw_data(batch_id=batch_id, orders=orders, events=events, seed=seed)}


def phase_bronze() -> dict:
    return run_bronze_ingestion()


def phase_silver() -> dict:
    return run_silver_transform()


def phase_quality() -> dict:
    result = run_quality_checks()
    return {
        "null_ratio_customer_email": result.null_ratio_customer_email,
        "duplicate_order_ratio": result.duplicate_order_ratio,
        "missing_product_fk_count": result.missing_product_fk_count,
        "passed": result.passed,
    }


def phase_gold() -> dict:
    return build_gold_mart()


def phase_kpi(limit: int = 10) -> list[tuple]:
    return query_daily_kpis(limit=limit)


def phase_monitor(limit: int = 20) -> dict:
    return run_health_report(limit=limit)


def _extract_row_count(payload: dict) -> int | None:
    for key in ("orders_rows", "fact_orders", "new_orders_files"):
        if key in payload and isinstance(payload[key], int):
            return payload[key]
    return None


def _execute_logged_phase(run_id: str, phase_name: str, phase_callable):
    started_at = datetime.now(timezone.utc)
    try:
        result = phase_callable()
        ended_at = datetime.now(timezone.utc)
        log_phase_result(
            run_id=run_id,
            phase=phase_name,
            status="success",
            started_at=started_at,
            ended_at=ended_at,
            row_count=_extract_row_count(result if isinstance(result, dict) else {}),
            detail=result if isinstance(result, dict) else {"value": result},
            error_message=None,
        )
        return result
    except Exception as error:
        ended_at = datetime.now(timezone.utc)
        log_phase_result(
            run_id=run_id,
            phase=phase_name,
            status="failed",
            started_at=started_at,
            ended_at=ended_at,
            row_count=None,
            detail=None,
            error_message=str(error),
        )
        raise


def run_all() -> dict:
    run_id = f"run_{uuid4().hex[:12]}"
    bronze = _execute_logged_phase(run_id, "bronze", phase_bronze)
    silver = _execute_logged_phase(run_id, "silver", phase_silver)
    quality = _execute_logged_phase(run_id, "quality", phase_quality)
    gold = _execute_logged_phase(run_id, "gold", phase_gold)
    return {
        "run_id": run_id,
        "bronze": bronze,
        "silver": silver,
        "quality": quality,
        "gold": gold,
    }