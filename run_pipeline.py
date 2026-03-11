from __future__ import annotations

import argparse
import json

from src.etl.pipeline import (
    phase_bronze,
    phase_generate,
    phase_gold,
    phase_kpi,
    phase_monitor,
    phase_quality,
    phase_silver,
    run_all,
)


def _print_json(payload) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description="E-commerce Lakehouse ETL Pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate_parser = subparsers.add_parser("generate", help="Generate synthetic raw data")
    generate_parser.add_argument("--batch-id", type=int, required=True)
    generate_parser.add_argument("--orders", type=int, default=1000)
    generate_parser.add_argument("--events", type=int, default=3000)
    generate_parser.add_argument("--seed", type=int, default=42)

    subparsers.add_parser("bronze", help="Run Bronze ingestion")
    subparsers.add_parser("silver", help="Run Silver transform")
    subparsers.add_parser("quality", help="Run Silver quality checks")
    subparsers.add_parser("gold", help="Build Gold mart")
    subparsers.add_parser("all", help="Run Bronze -> Silver -> Quality -> Gold")
    monitor_parser = subparsers.add_parser("monitor", help="Show ETL monitoring report")
    monitor_parser.add_argument("--limit", type=int, default=20)

    kpi_parser = subparsers.add_parser("query-kpi", help="Query KPI view")
    kpi_parser.add_argument("--limit", type=int, default=10)

    args = parser.parse_args()

    if args.command == "generate":
        _print_json(
            phase_generate(
                batch_id=args.batch_id,
                orders=args.orders,
                events=args.events,
                seed=args.seed,
            )
        )
    elif args.command == "bronze":
        _print_json(phase_bronze())
    elif args.command == "silver":
        _print_json(phase_silver())
    elif args.command == "quality":
        _print_json(phase_quality())
    elif args.command == "gold":
        _print_json(phase_gold())
    elif args.command == "all":
        _print_json(run_all())
    elif args.command == "monitor":
        _print_json(phase_monitor(limit=args.limit))
    elif args.command == "query-kpi":
        rows = phase_kpi(limit=args.limit)
        _print_json(
            [
                {
                    "order_date": str(row[0]),
                    "total_orders": row[1],
                    "revenue": row[2],
                    "aov": row[3],
                    "active_customers": row[4],
                }
                for row in rows
            ]
        )


if __name__ == "__main__":
    main()