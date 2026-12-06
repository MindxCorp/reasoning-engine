#!/bin/bash

# Resolve repository root dynamically
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CYCLE_MANAGER="$SCRIPT_DIR/cycle_manager.py"
DASHBOARD_SERVER="$SCRIPT_DIR/web/server.py"
LOG_DIR="$SCRIPT_DIR/logs"
DASHBOARD_LOG="$LOG_DIR/dashboard_server.log"
INTERVAL=5  # seconds between cycles

mkdir -p "$LOG_DIR"

# Start Mission Control server if not running
if ! pgrep -f "$DASHBOARD_SERVER" > /dev/null; then
  echo "Starting Mission Control server..."
  nohup python3 "$DASHBOARD_SERVER" > "$DASHBOARD_LOG" 2>&1 &
  echo "Dashboard log: $DASHBOARD_LOG"
else
  echo "Mission Control server already running."
fi

# Start headless cycle manager loop
echo "Starting cycle manager loop..."
while true; do
  TIMESTAMP=$(date +"%Y-%m-%d_%H-%M-%S")
  LOG_FILE="$LOG_DIR/system.log"

  echo "Running cycle at $TIMESTAMP..."
  python3 "$CYCLE_MANAGER" >> "$LOG_FILE" 2>&1

  EXIT_CODE=$?
  if [ $EXIT_CODE -ne 0 ]; then
    echo "cycle_manager.py exited with code $EXIT_CODE at $TIMESTAMP. Check $LOG_FILE"
  fi

  sleep $INTERVAL
done
