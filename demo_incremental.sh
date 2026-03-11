#!/bin/bash
# Chạy incremental load sample

set -e

PROJECT_DIR="/Users/apple/Desktop/my_project"
PYTHON_BIN="/usr/bin/python3"

cd "$PROJECT_DIR"

echo "Incremental load sample"
echo "======================="
echo ""

echo "Generating new data batch (Batch 2: 600 orders, 2000 events)..."
$PYTHON_BIN run_pipeline.py generate --batch-id 2 --orders 600 --events 2000 > /dev/null
echo "Batch 2 generated"

echo ""
echo "Running ETL with incremental data..."
$PYTHON_BIN run_pipeline.py all > /dev/null
echo "ETL completed (Bronze only processed new files)"

echo ""
echo "Updated KPI Metrics:"
echo "======================="
$PYTHON_BIN run_pipeline.py query-kpi --limit 5

echo ""
echo "Incremental data has been processed."
echo ""
echo "Note: Bronze chỉ nạp file batch_2, Silver/Gold tích hợp dữ liệu mới"
