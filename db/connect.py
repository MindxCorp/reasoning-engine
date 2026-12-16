# db/connect.py
import os
import re
import sqlite3
import datetime
from pathlib import Path
from dotenv import load_dotenv

local_env = Path(__file__).resolve().parent.parent / ".env"
if local_env.exists():
    try:
        load_dotenv(local_env)
    except Exception:
        pass

DB_DIR = Path(__file__).resolve().parent
SQLITE_DB_PATH = DB_DIR / "reasoning_engine.db"


class SQLiteCursorWrapper:
    """Wrapper around sqlite3.Cursor to provide MySQL-compatible syntax and dict results."""

    def __init__(self, cursor):
        self.cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cursor.close()

    def _convert_query(self, query: str) -> str:
        # Replace NOW() with CURRENT_TIMESTAMP
        q = re.sub(r'\bNOW\(\)', 'CURRENT_TIMESTAMP', query, flags=re.IGNORECASE)
        # Handle NOW() - INTERVAL X HOUR
        q = re.sub(r"CURRENT_TIMESTAMP\s*-\s*INTERVAL\s+(\d+)\s+HOUR", r"datetime('now', '-\1 hours')", q, flags=re.IGNORECASE)
        # Replace MySQL JSON_EXTRACT(col, '$.key') with json_extract(col, '$.key')
        q = re.sub(r'JSON_EXTRACT\s*\(', 'json_extract(', q, flags=re.IGNORECASE)
        # Replace %s with ?
        q = q.replace('%s', '?')
        # Replace ON DUPLICATE KEY UPDATE with ON CONFLICT (if applicable, else handled in execute)
        return q

    def execute(self, query: str, params=None):
        converted = self._convert_query(query)
        # Handle MySQL "ON DUPLICATE KEY UPDATE"
        if "ON DUPLICATE KEY UPDATE" in converted.upper():
            # For system_state (id=1):
            if "system_state" in converted.lower() and "INSERT INTO system_state" in converted:
                # Convert to INSERT OR REPLACE INTO system_state
                clean_insert = converted.split("ON DUPLICATE KEY UPDATE")[0].strip()
                clean_insert = re.sub(r'INSERT INTO system_state', 'INSERT OR REPLACE INTO system_state', clean_insert, flags=re.IGNORECASE)
                converted = clean_insert
            elif "generators" in converted.lower() and "INSERT INTO generators" in converted:
                clean_insert = converted.split("ON DUPLICATE KEY UPDATE")[0].strip()
                clean_insert = re.sub(r'INSERT INTO generators', 'INSERT OR REPLACE INTO generators', clean_insert, flags=re.IGNORECASE)
                converted = clean_insert

        if params is None:
            self.cursor.execute(converted)
        else:
            # Convert any non-primitive types if necessary
            clean_params = []
            for p in params:
                if isinstance(p, (datetime.date, datetime.datetime)):
                    clean_params.append(p.isoformat())
                else:
                    clean_params.append(p)
            self.cursor.execute(converted, clean_params)
        return self

    def executemany(self, query: str, seq_of_params):
        converted = self._convert_query(query)
        self.cursor.executemany(converted, seq_of_params)
        return self

    def fetchone(self):
        row = self.cursor.fetchone()
        if row is None:
            return None
        return dict(row)

    def fetchall(self):
        rows = self.cursor.fetchall()
        return [dict(r) for r in rows]

    @property
    def rowcount(self):
        return self.cursor.rowcount


class SQLiteConnectionWrapper:
    """Wrapper around sqlite3.Connection to provide a MySQL-like interface."""

    def __init__(self, conn):
        self.conn = conn

    def cursor(self, dictionary=True):
        cur = self.conn.cursor()
        return SQLiteCursorWrapper(cur)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()


def init_sqlite_schema(conn):
    """Initializes tables and seeds core records in SQLite if missing."""
    schema = """
    CREATE TABLE IF NOT EXISTS system_state (
        id INTEGER PRIMARY KEY,
        current_cycle_id TEXT,
        current_task_id TEXT,
        next_agent TEXT,
        current_task_mode TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS task_queue (
        task_id TEXT PRIMARY KEY,
        cycle_id TEXT,
        reasoning_type TEXT,
        reasoning_subtype TEXT,
        domain TEXT,
        program TEXT,
        input TEXT,
        expected_output TEXT,
        examples TEXT,
        student_output TEXT,
        student_reasoning TEXT,
        status TEXT DEFAULT 'pending',
        retry_count INTEGER DEFAULT 0,
        complexity_score REAL DEFAULT 1.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cycle_log (
        id TEXT PRIMARY KEY,
        cycle_id TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        task_id TEXT,
        reasoning_type TEXT,
        domain TEXT,
        program TEXT,
        input TEXT,
        expected_output TEXT,
        student_answer TEXT,
        reasoning_path TEXT,
        evaluation TEXT
    );

    CREATE TABLE IF NOT EXISTS reasoning_types (
        name TEXT PRIMARY KEY,
        description TEXT,
        prototype TEXT,
        active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS generators (
        name TEXT PRIMARY KEY,
        path TEXT,
        registered INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS task_performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT,
        reasoning_type TEXT,
        reasoning_subtype TEXT,
        domain TEXT,
        cycle_id TEXT,
        complexity_score INTEGER DEFAULT 1,
        success INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS agent_tasks (
        id TEXT PRIMARY KEY,
        type TEXT,
        description TEXT,
        target_tool TEXT,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS agent_trace_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cycle_id TEXT,
        agent_name TEXT,
        phase TEXT,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS reflection_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cycle_id TEXT,
        task_id TEXT,
        agent_name TEXT,
        reflection TEXT,
        category TEXT,
        reasoning_type TEXT,
        domain TEXT,
        importance_score REAL DEFAULT 0.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS student_attempts (
        attempt_id TEXT PRIMARY KEY,
        task_id TEXT,
        cycle_id TEXT,
        agent_name TEXT,
        reasoning_type TEXT,
        domain TEXT,
        answer TEXT,
        reasoning_path TEXT,
        passed INTEGER DEFAULT 0,
        attempt_number INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS tester_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT,
        cycle_id TEXT,
        attempt_number INTEGER DEFAULT 1,
        test_result TEXT,
        hint_text TEXT,
        final_outcome TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS distillation_dataset (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT,
        cycle_id TEXT,
        reasoning_type TEXT,
        domain TEXT,
        complexity_score REAL,
        student_attempt TEXT,
        reasoning_path TEXT,
        attempt_number INTEGER,
        test_result TEXT,
        hint_given TEXT,
        final_outcome TEXT,
        reflection TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS complexity_targets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reasoning_type TEXT,
        domain TEXT,
        min_cx INTEGER DEFAULT 1,
        max_cx INTEGER DEFAULT 5,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(reasoning_type, domain)
    );

    CREATE TABLE IF NOT EXISTS curriculum_targets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reasoning_type TEXT,
        domain TEXT,
        target_min INTEGER DEFAULT 1,
        target_max INTEGER DEFAULT 5,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(reasoning_type, domain)
    );

    CREATE TABLE IF NOT EXISTS curriculum_domains (
        domain TEXT PRIMARY KEY,
        active INTEGER DEFAULT 1,
        priority INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS principal_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reasoning_type TEXT,
        domain TEXT,
        decision_type TEXT,
        value INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS tool_registry (
        name TEXT PRIMARY KEY,
        description TEXT,
        module_path TEXT,
        function_name TEXT,
        input_format TEXT,
        active INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS tool_reflections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tool_name TEXT,
        success_rate REAL,
        action TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS reasoning_evolution (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cycle_id TEXT,
        reasoning_type TEXT,
        domain TEXT,
        complexity_score INTEGER,
        passed INTEGER,
        agent_name TEXT,
        parent_type TEXT,
        mutated_name TEXT,
        base_type TEXT,
        modifier TEXT,
        performance_score REAL DEFAULT 0.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    cur = conn.cursor()
    cur.executescript(schema)

    # Seed all 8 curriculum domains if empty (for general cross-subject mastery)
    cur.execute("SELECT COUNT(*) FROM curriculum_domains")
    if cur.fetchone()[0] == 0:
        domains = [
            ("math", 1, 10),
            ("logic", 1, 9),
            ("physics", 1, 8),
            ("computer_science", 1, 8),
            ("ethics", 1, 7),
            ("biology", 1, 7),
            ("legal", 1, 6),
            ("general", 1, 6),
        ]
        cur.executemany("INSERT INTO curriculum_domains (domain, active, priority) VALUES (?, ?, ?)", domains)

    # Seed core reasoning types if empty
    cur.execute("SELECT COUNT(*) FROM reasoning_types")
    if cur.fetchone()[0] == 0:
        rtypes = [
            ("deduction", "Deductive logical syllogism and rule application", "{}", 1),
            ("abduction", "Abductive inference to the best plausible explanation", "{}", 1),
            ("induction", "Inductive rule generalization from patterns", "{}", 1),
            ("fuzzy_deduction", "Soft logic and probabilistic deduction", "{}", 1),
            ("counterfactual", "Counterfactual conditional negation and hypotheticals", "{}", 1),
            ("teleological", "Goal-directed planning and functional reasoning", "{}", 1),
            ("analogical", "Relational mapping across analogous domains", "{}", 1),
            ("causal_induction", "Causal pattern inference from observations", "{}", 1),
            ("contrastive", "Differential diagnosis between contrasting scenarios", "{}", 1),
            ("philosophical_deduction", "Normative syllogistic deduction from philosophical premises", "{}", 1),
            ("symbolic_logic", "Classical symbolic logic inference rules", "{}", 1),
            ("teleo-abduction", "Hybrid teleological and abductive reasoning", "{}", 1),
        ]
        cur.executemany("INSERT INTO reasoning_types (name, description, prototype, active) VALUES (?, ?, ?, ?)", rtypes)

    # Seed tools if empty
    cur.execute("SELECT COUNT(*) FROM tool_registry")
    if cur.fetchone()[0] == 0:
        tools = [
            ("triplet_executor", "Verifies program input-output execution triplets in a safe sandbox", "executor.triplet_executor", "validate_triplet", "triplet", 1),
            ("dag_explorer", "Explores causal graphs and cause-effect chains", "tools.dag_explorer", "query_dag", "causal_query", 1),
            ("symbolic_planner", "Rule-based planner to achieve goals given facts and constraints", "tools.symbolic_planner", "plan", "goal+constraints", 1),
            ("symbolic_verifier", "Mathematically verifies propositional logic validity and computes counter-models using SymPy SAT", "tools.symbolic_verifier", "check_logic", "premises+conclusion", 1),
        ]
        cur.executemany("INSERT INTO tool_registry (name, description, module_path, function_name, input_format, active) VALUES (?, ?, ?, ?, ?, ?)", tools)
    else:
        # Ensure symbolic_verifier is present
        cur.execute("SELECT name FROM tool_registry WHERE name = 'symbolic_verifier'")
        if not cur.fetchone():
            cur.execute("INSERT INTO tool_registry (name, description, module_path, function_name, input_format, active) VALUES (?, ?, ?, ?, ?, ?)",
                        ("symbolic_verifier", "Mathematically verifies propositional logic validity and computes counter-models using SymPy SAT", "tools.symbolic_verifier", "check_logic", "premises+conclusion", 1))

    conn.commit()


def get_sqlite_connection():
    conn = sqlite3.connect(str(SQLITE_DB_PATH), check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    init_sqlite_schema(conn)
    return SQLiteConnectionWrapper(conn)


class PyMySQLWrapper:
    """Wraps PyMySQL connection to accept dictionary=True in cursor()"""
    def __init__(self, conn):
        self.conn = conn

    def cursor(self, dictionary=True):
        import pymysql.cursors
        if dictionary:
            return self.conn.cursor(cursor=pymysql.cursors.DictCursor)
        return self.conn.cursor()

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()


def get_connection():
    """
    Returns a database connection:
    1. Tries PyMySQL / MySQL if USE_SQLITE is not set and host is reachable.
    2. Seamlessly falls back to local SQLite if MySQL is unavailable or offline.
    """
    use_sqlite = os.getenv("USE_SQLITE", "0").lower() in ("1", "true", "yes")
    if not use_sqlite:
        host = os.getenv("MYSQL_HOST", "127.0.0.1")
        if host == "localhost":
            host = "127.0.0.1"
        user = os.getenv("MYSQL_USER", "archivist")
        password = os.getenv("MYSQL_PASSWORD", "")
        database = os.getenv("MYSQL_DATABASE", "reasoning_engine")

        try:
            import pymysql
            from pymysql.constants import CLIENT
            raw_conn = pymysql.connect(
                host=host,
                user=user,
                password=password,
                database=database,
                charset="utf8mb4",
                connect_timeout=3,
                client_flag=CLIENT.FOUND_ROWS,
            )
            return PyMySQLWrapper(raw_conn)
        except Exception:
            # Fallback directly to SQLite
            pass

    return get_sqlite_connection()
