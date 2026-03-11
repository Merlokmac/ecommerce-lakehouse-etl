from __future__ import annotations

import importlib
from datetime import datetime, timedelta

airflow_spec = importlib.util.find_spec("airflow")

if airflow_spec is not None:
    airflow_module = importlib.import_module("airflow")
    operators_module = importlib.import_module("airflow.operators.bash")
    DAG = airflow_module.DAG
    BashOperator = operators_module.BashOperator
else:
    DAG = None
    BashOperator = None


PROJECT_DIR = "/Users/apple/Desktop/my_project"
PYTHON_BIN = "/Users/apple/Desktop/my_project/.venv/bin/python"


default_args = {
    "owner": "data-eng",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}


if DAG is not None and BashOperator is not None:
    with DAG(
        dag_id="ecommerce_lakehouse_daily",
        default_args=default_args,
        description="Daily ETL for e-commerce lakehouse",
        start_date=datetime(2026, 3, 10),
        schedule="0 * * * *",
        catchup=False,
        max_active_runs=1,
        tags=["lakehouse", "ecommerce", "etl"],
    ) as dag:
        generate_raw = BashOperator(
            task_id="generate_raw_batch",
            bash_command=(
                f"cd {PROJECT_DIR} && "
                f"{PYTHON_BIN} run_pipeline.py generate --batch-id {{{{ ds_nodash }}}} --orders 500 --events 1500"
            ),
        )

        run_etl = BashOperator(
            task_id="run_etl_all",
            bash_command=f"cd {PROJECT_DIR} && {PYTHON_BIN} run_pipeline.py all",
        )

        monitor_report = BashOperator(
            task_id="monitor_report",
            bash_command=f"cd {PROJECT_DIR} && {PYTHON_BIN} run_pipeline.py monitor --limit 10",
        )

        generate_raw >> run_etl >> monitor_report