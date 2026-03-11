#!/bin/bash
# Chạy dashboard standalone

PROJECT_DIR="/Users/apple/Desktop/my_project"
PYTHON_BIN="/usr/bin/python3"

cd "$PROJECT_DIR"

echo "Starting BI Dashboard (Streamlit)..."
echo ""
echo "Dashboard sẽ mở tại http://localhost:8501"
echo "Nhấn Ctrl+C để tắt"
echo ""

$PYTHON_BIN -m streamlit run dashboard/app.py
