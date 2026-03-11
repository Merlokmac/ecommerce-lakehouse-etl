#!/bin/bash
# Chạy sample workflow end-to-end

set -e

echo "Starting E-commerce Lakehouse sample run..."

PROJECT_DIR="/Users/apple/Desktop/my_project"
PYTHON_BIN="/usr/bin/python3"

cd "$PROJECT_DIR"

echo "Installing dependencies..."
$PYTHON_BIN -m pip install -r requirements.txt -q

echo "Generating raw data (Batch 1)..."
$PYTHON_BIN run_pipeline.py generate --batch-id 1 --orders 2000 --events 5000 > /dev/null
echo "Generated: 2000 orders, 5000 clickstream events, 50 products"

echo "Running ETL Pipeline (Bronze -> Silver -> Gold)..."
$PYTHON_BIN run_pipeline.py all > /dev/null
echo "Pipeline completed successfully"

echo ""
echo "Daily KPI Metrics (Top 5):"
echo "================================"
$PYTHON_BIN run_pipeline.py query-kpi --limit 5

echo ""
echo "ETL Monitoring Report:"
echo "================================"
$PYTHON_BIN run_pipeline.py monitor --limit 3

echo ""
echo "Sample run complete."
echo ""
echo "Next steps:"
echo "   1. View BI Dashboard: streamlit run dashboard/app.py"
echo "   2. Incremental load:  bash demo_incremental.sh"
echo "   3. Run Airflow DAG:   bash start_airflow.sh"
