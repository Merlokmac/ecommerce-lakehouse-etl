#!/bin/bash
# Dừng Airflow (webserver + scheduler)

AIRFLOW_HOME="/Users/apple/Desktop/my_project/orchestration/airflow"

echo "Stopping Airflow..."

if [ -f "$AIRFLOW_HOME/webserver.pid" ]; then
    WEB_PID=$(cat "$AIRFLOW_HOME/webserver.pid")
    if kill -0 "$WEB_PID" 2>/dev/null; then
        kill "$WEB_PID"
        echo "   Webserver (PID $WEB_PID) stopped"
    else
        echo "   Webserver PID $WEB_PID not found"
    fi
    rm -f "$AIRFLOW_HOME/webserver.pid"
else
    echo "   Webserver PID file not found"
fi

if [ -f "$AIRFLOW_HOME/scheduler.pid" ]; then
    SCH_PID=$(cat "$AIRFLOW_HOME/scheduler.pid")
    if kill -0 "$SCH_PID" 2>/dev/null; then
        kill "$SCH_PID"
        echo "   Scheduler (PID $SCH_PID) stopped"
    else
        echo "   Scheduler PID $SCH_PID not found"
    fi
    rm -f "$AIRFLOW_HOME/scheduler.pid"
else
    echo "   Scheduler PID file not found"
fi

pkill -f "airflow webserver" 2>/dev/null && echo "   Killed orphan webserver processes"
pkill -f "airflow scheduler" 2>/dev/null && echo "   Killed orphan scheduler processes"

echo "Airflow stopped"
