#!/bin/bash
# Trigger DAG thủ công và theo dõi kết quả

PROJECT_DIR="/Users/apple/Desktop/my_project"
VENV_ACTIVATE="$PROJECT_DIR/.venv/bin/activate"

export AIRFLOW_HOME="$PROJECT_DIR/orchestration/airflow"
source "$VENV_ACTIVATE"

DAG_ID="ecommerce_lakehouse_daily"
RUN_ID="manual_$(date +%Y%m%d_%H%M%S)"

echo "Triggering DAG: $DAG_ID"
echo "   Run ID: $RUN_ID"
echo ""

airflow dags trigger "$DAG_ID" --run-id "$RUN_ID" 2>&1 | tail -2

echo ""
echo "Waiting for DAG completion..."
echo "   View: http://localhost:8080/dags/$DAG_ID/grid"
echo ""

TIMEOUT=120
ELAPSED=0
while [ $ELAPSED -lt $TIMEOUT ]; do
    STATUS=$(airflow dags list-runs -d "$DAG_ID" --no-backfill 2>/dev/null | grep "$RUN_ID" | awk '{print $NF}')
    if [ "$STATUS" = "success" ]; then
        echo "DAG completed successfully in $ELAPSED seconds"
        echo ""
        echo "Latest KPI snapshot:"
        python "$PROJECT_DIR/run_pipeline.py" query-kpi --limit 3
        exit 0
    elif [ "$STATUS" = "failed" ]; then
        echo "DAG failed after $ELAPSED seconds"
        echo "   Log view: http://localhost:8080/dags/$DAG_ID/grid"
        exit 1
    fi
    sleep 5
    ELAPSED=$((ELAPSED + 5))
    printf "."
done

echo ""
echo "Timeout after $TIMEOUT seconds; DAG is still running."
echo "   Follow progress at: http://localhost:8080/dags/$DAG_ID/grid"
