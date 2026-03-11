from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from .utils import load_config, resolve_path


def _warehouse_path() -> Path:
    config = load_config()
    gold_root = resolve_path(config["paths"]["gold"])
    return gold_root / "warehouse.duckdb"


def _ensure_log_table(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS etl_run_log (
            run_id VARCHAR,
            phase VARCHAR,
            status VARCHAR,
            started_at TIMESTAMP,
            ended_at TIMESTAMP,
            duration_seconds DOUBLE,
            row_count BIGINT,
            detail_json VARCHAR,
            error_message VARCHAR
        );
        """
    )


def log_phase_result(
    run_id: str,
    phase: str,
    status: str,
    started_at: datetime,
    ended_at: datetime,
    row_count: int | None,
    detail: dict[str, Any] | None,
    error_message: str | None,
) -> None:
    warehouse = _warehouse_path()
    conn = duckdb.connect(str(warehouse))
    try:
        _ensure_log_table(conn)
        duration_seconds = (ended_at - started_at).total_seconds()
        conn.execute(
            """
            INSERT INTO etl_run_log (
                run_id,
                phase,
                status,
                started_at,
                ended_at,
                duration_seconds,
                row_count,
                detail_json,
                error_message
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                phase,
                status,
                started_at,
                ended_at,
                duration_seconds,
                row_count,
                str(detail or {}),
                error_message,
            ],
        )
    finally:
        conn.close()


def run_health_report(limit: int = 20) -> dict[str, Any]:
    warehouse = _warehouse_path()
    conn = duckdb.connect(str(warehouse))
    try:
        _ensure_log_table(conn)

        latest_logs = conn.execute(
            """
            SELECT
                run_id,
                phase,
                status,
                started_at,
                ended_at,
                ROUND(duration_seconds, 3) AS duration_seconds,
                row_count,
                error_message
            FROM etl_run_log
            ORDER BY started_at DESC
            LIMIT ?
            """,
            [limit],
        ).fetchall()

        status_counts = conn.execute(
            """
            SELECT status, COUNT(*) AS total
            FROM etl_run_log
            GROUP BY status
            ORDER BY total DESC
            """
        ).fetchall()

        freshness = conn.execute(
            """
            SELECT
                CASE
                    WHEN EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'fact_orders')
                    THEN (SELECT MAX(order_date) FROM fact_orders)
                    ELSE NULL
                END AS max_order_date
            """
        ).fetchone()

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "max_order_date": str(freshness[0]) if freshness and freshness[0] else None,
            "status_counts": [{"status": row[0], "total": row[1]} for row in status_counts],
            "latest_logs": [
                {
                    "run_id": row[0],
                    "phase": row[1],
                    "status": row[2],
                    "started_at": str(row[3]),
                    "ended_at": str(row[4]),
                    "duration_seconds": row[5],
                    "row_count": row[6],
                    "error_message": row[7],
                }
                for row in latest_logs
            ],
        }
    finally:
        conn.close()