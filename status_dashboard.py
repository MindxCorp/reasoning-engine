# status_dashboard.py

from db.connect import get_connection

def show_tool_status():
    print("\n🔧 TOOLS STATUS")
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT name, description, active FROM tool_registry ORDER BY name")
        for row in cur.fetchall():
            status = "✅ ACTIVE" if row["active"] else "❌ DISABLED"
            print(f"- {row['name']:20} | {status} | {row['description']}")


def show_tool_scores():
    print("\n📊 TOOL SUCCESS RATES")
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT tool_name, success_rate, action, MAX(timestamp) as last_eval
            FROM tool_reflections
            GROUP BY tool_name
            ORDER BY tool_name
        """)
        for row in cur.fetchall():
            rate = row["success_rate"] * 100
            print(f"- {row['tool_name']:20} | Success: {rate:.1f}% | Action: {row['action']}")


def show_reasoning_stats():
    print("\n🧠 REASONING PERFORMANCE (by type/domain)")
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT reasoning_type, domain,
                   COUNT(*) as total,
                   SUM(success) as success
            FROM task_performance
            GROUP BY reasoning_type, domain
        """)
        for row in cur.fetchall():
            total = row["total"]
            success = row["success"]
            rate = (success / total) * 100 if total else 0
            key = f"{row['reasoning_type']}::{row['domain']}"
            print(f"- {key:30} | {success}/{total} ({rate:.1f}%)")


def show_pending_tasks():
    print("\n📋 PENDING TASKS")
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT type, description, target_tool FROM agent_tasks WHERE status = 'pending'")
        rows = cur.fetchall()
        if not rows:
            print("🎉 No pending tasks.")
        for task in rows:
            print(f"- {task['type']:12} | {task['description']}")


def show_reasoning_evolution():
    print("\n🧬 REASONING TYPES & MUTATIONS")
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT r.name, r.active, r.prototype,
                   COUNT(p.id) AS total,
                   SUM(p.success) AS correct,
                   IFNULL(SUM(p.success) / COUNT(p.id), 0) AS accuracy,
                   e.parent_type, e.performance_score
            FROM reasoning_types r
            LEFT JOIN task_performance p ON p.reasoning_type = r.name
            LEFT JOIN reasoning_evolution e ON e.mutated_name = r.name
            GROUP BY r.name
            ORDER BY accuracy DESC
        """)
        rows = cur.fetchall()

    print(f"{'Type':25} {'Total':>5} {'✓':>5} {'%':>6} {'Status':>9} {'Parent':>12} {'Mutation':>14}")
    print("-" * 80)
    for row in rows:
        name = row["name"]
        total = row["total"]
        correct = row["correct"] or 0
        accuracy = row["accuracy"] * 100 if total else 0.0
        status = "✅ Active" if row["active"] else "❌ Off"
        parent = row["parent_type"] or "-"
        proto = row["prototype"]
        modifier = "-"
        if proto:
            try:
                import json
                p = json.loads(proto)
                if isinstance(p, list) and len(p) > 1:
                    modifier = p[1].get("modifier", "-")
            except:
                pass
        print(f"{name:25} {total:>5} {correct:>5} {accuracy:>5.1f}% {status:>9} {parent:>12} {modifier:>14}")
    print("=" * 80)


def show_model_evolution():
    print("\n🚀 MODEL GENERATION & DISTILLATION STATUS")
    try:
        from evolution.model_evolver import load_manifest
        from memory.evolutionary_memory import MEMORY_FILE
        import json
        manifest = load_manifest()
        print(f"- Active Model Generation : {manifest.get('current_generation')}")

        conn = get_connection()
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT COUNT(*) AS total, SUM(CASE WHEN test_result = 'pass' THEN 1 ELSE 0 END) AS passed FROM distillation_dataset")
            d_row = cur.fetchone() or {"total": 0, "passed": 0}

        total_staged = d_row["total"] or 0
        total_passed = d_row["passed"] or 0
        print(f"- Total Traces Staged     : {total_staged} ({total_passed} verified passing)")

        exemplar_count = 0
        if MEMORY_FILE.exists():
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                mem = json.load(f)
                exemplar_count = sum(len(v) for v in mem.values())
        print(f"- Evolved Memory Exemplars: {exemplar_count} live in-context traces")

        history = manifest.get("history", [])
        if len(history) > 1:
            print("  Generation History:")
            for h in history:
                print(f"    • {h.get('generation')}: {h.get('distilled_samples')} samples ({h.get('status')})")
    except Exception as e:
        print(f"  (Evolution status unavailable: {e})")


def show_dashboard():
    print("📊 Reasoning Engine Status Dashboard")
    print("=" * 80)
    show_model_evolution()
    show_tool_status()
    show_tool_scores()
    show_reasoning_stats()
    show_pending_tasks()
    show_reasoning_evolution()
    print("=" * 80)

if __name__ == "__main__":
    show_dashboard()
