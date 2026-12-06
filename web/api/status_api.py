# /reasoning_engine/web/api/status_api.py

import os
from flask import Flask, jsonify
from db.connect import get_connection


app = Flask(__name__)

@app.route("/api/state")
def get_system_state():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM system_state WHERE id = 1")
        state = cur.fetchone()
    return jsonify(state or {})

@app.route("/api/trace")
def get_agent_log():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT agent_name, phase, message, created_at
            FROM agent_trace_log
            ORDER BY created_at DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
    return jsonify(rows)

@app.route("/api/tools")
def get_tool_status():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT name, description, active
            FROM tool_registry
            ORDER BY name
        """)
        rows = cur.fetchall()
    return jsonify(rows)

@app.route("/api/reasoning")
def get_reasoning_types():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT r.name, r.active, r.prototype,
                   COUNT(p.id) AS total,
                   SUM(p.success) AS correct,
                   IFNULL(SUM(p.success) / COUNT(p.id), 0) AS accuracy
            FROM reasoning_types r
            LEFT JOIN task_performance p ON p.reasoning_type = r.name
            GROUP BY r.name
            ORDER BY accuracy DESC
        """)
        rows = cur.fetchall()
    return jsonify(rows)

@app.route("/api/failures")
def get_failures():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT p.reasoning_type, p.domain, p.complexity_score,
                   COUNT(*) AS total,
                   SUM(CASE WHEN p.success = 0 THEN 1 ELSE 0 END) AS failures
            FROM task_performance p
            GROUP BY p.reasoning_type, p.domain, p.complexity_score
            HAVING failures >= 3
            ORDER BY failures DESC
            LIMIT 10
        """)
        rows = cur.fetchall()
    return jsonify(rows)

@app.route("/api/systemlog")
def get_system_log():
    LOG_PATH = "/reasoning_engine/web/logs/system.log"
    NUM_LINES = 100

    if not os.path.exists(LOG_PATH):
        return jsonify({
            "lines": ["[log missing] system.log not found"],
            "last_modified": None
        })

    try:
        with open(LOG_PATH, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            block = -1024
            data = b""
            while size > 0 and len(data.splitlines()) < NUM_LINES:
                f.seek(max(size + block, 0), os.SEEK_SET)
                data = f.read(min(-block, size)) + data
                block *= 2
                size += block

        lines = data.decode(errors="ignore").splitlines()[-NUM_LINES:]
        last_modified = os.path.getmtime(LOG_PATH)

        return jsonify({
            "lines": lines,
            "last_modified": last_modified
        })

    except Exception as e:
        return jsonify({
            "lines": [f"[error reading system.log] {str(e)}"],
            "last_modified": None
        })
    
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3080, debug=True)
