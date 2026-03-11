#!/bin/bash
# Khởi động Airflow (webserver + scheduler) chạy nền

set -e

PROJECT_DIR="/Users/apple/Desktop/my_project"
AIRFLOW_HOME="$PROJECT_DIR/orchestration/airflow"
VENV_ACTIVATE="$PROJECT_DIR/.venv/bin/activate"
LOG_DIR="$AIRFLOW_HOME/logs/startup"

mkdir -p "$LOG_DIR"

export AIRFLOW_HOME="$AIRFLOW_HOME"
source "$VENV_ACTIVATE"

if [ -f "$AIRFLOW_HOME/webserver.pid" ] && kill -0 "$(cat "$AIRFLOW_HOME/webserver.pid")" 2>/dev/null; then
    echo "Airflow is already running."
    echo "   Webserver: http://localhost:8080"
    echo "   To stop: bash stop_airflow.sh"
    exit 0
fi

echo "Starting Airflow..."
echo "   AIRFLOW_HOME: $AIRFLOW_HOME"
echo ""

echo "Starting scheduler..."
airflow scheduler \
    --pid "$AIRFLOW_HOME/scheduler.pid" \
    --log-file "$LOG_DIR/scheduler.log" \
    --daemon

echo "Starting webserver..."
airflow webserver \
    --port 8080 \
    --pid "$AIRFLOW_HOME/webserver.pid" \
    --log-file "$LOG_DIR/webserver.log" \
    --daemon

echo "Waiting for webserver..."
for i in $(seq 1 20); do
    if curl -s http://localhost:8080/health >/dev/null 2>&1; then
        echo ""
        echo "Airflow is ready."
        echo ""
        echo "URL: http://localhost:8080"
        echo "User: admin"
        echo "Password: admin"
        echo ""
        echo "DAG view: http://localhost:8080/dags/ecommerce_lakehouse_daily"
        echo "Stop command: bash stop_airflow.sh"
        echo "Webserver log: $LOG_DIR/webserver.log"
        echo "Scheduler log: $LOG_DIR/scheduler.log"
        exit 0
    fi
    sleep 2
    printf "."
done

echo ""
echo "Webserver did not respond after 40 seconds."
echo "Check log: tail -f $LOG_DIR/webserver.log"
