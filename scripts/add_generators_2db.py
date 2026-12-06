# scripts/add_generators_2db.py
import sys
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db.connect import get_connection

TASKS_DIR = ROOT_DIR / "tasks"

# Entries to register
entries = [
    ("abduction", str(TASKS_DIR / "abduction.py")),
    ("analogical", str(TASKS_DIR / "analogical.py")),
    ("causal_induction", str(TASKS_DIR / "causal_induction.py")),
    ("contrastive", str(TASKS_DIR / "contrastive.py")),
    ("counterfactual", str(TASKS_DIR / "counterfactual.py")),
    ("deduction", str(TASKS_DIR / "deduction.py")),
    ("fuzzy_deduction", str(TASKS_DIR / "fuzzy_deduction.py")),
    ("teleo-abduction", str(TASKS_DIR / "hybrid" / "teleo_abduction.py")),
    ("induction", str(TASKS_DIR / "induction.py")),
    ("symbolic_logic", str(TASKS_DIR / "logic_rules.py")),
    ("philosophical_deduction", str(TASKS_DIR / "philosophical.py")),
    ("teleological", str(TASKS_DIR / "teleological.py")),
]


def register_generators():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        for name, path in entries:
            now = datetime.now()

            # 1. Insert into `reasoning_types` if missing
            cur.execute("SELECT name FROM reasoning_types WHERE name = %s", (name,))
            if not cur.fetchone():
                cur.execute("""
                    INSERT INTO reasoning_types (name, description, prototype, active, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    name,
                    f"{name.replace('_', ' ').title()} reasoning task type.",
                    '{}',
                    1,
                    now
                ))
                print(f"🧠 Added reasoning_type: {name}")

            # 2. Insert into `generators` if missing
            cur.execute("SELECT name FROM generators WHERE name = %s", (name,))
            if not cur.fetchone():
                cur.execute("""
                    INSERT INTO generators (name, path, registered, created_at)
                    VALUES (%s, %s, %s, %s)
                """, (
                    name,
                    path,
                    1,
                    now
                ))
                print(f"⚙️  Registered generator: {name}")

        conn.commit()
    conn.close()
    print("✅ Generator + reasoning_types registration complete.")


if __name__ == "__main__":
    register_generators()
