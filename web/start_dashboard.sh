#!/bin/bash

API_SCRIPT="/reasoning_engine/web/api/status_api.py"
LOG_DIR="/reasoning_engine/logs"
LOG_FILE="$LOG_DIR/dashboard_api.log"

mkdir -p "$LOG_DIR"

echo "🚀 Starting dashboard API..."
nohup python3 "$API_SCRIPT" > "$LOG_FILE" 2>&1 &

echo "📡 Dashboard API running. Logs: $LOG_FILE"
