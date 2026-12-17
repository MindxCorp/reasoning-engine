# web/server.py
"""
Cognitive Reasoning Engine - Live Mission Control Server.
FastAPI + Uvicorn server providing:
1. Real-time control of the loop (Start, Stop, Step, Reset).
2. Live streaming of agent dialogue and reasoning traces.
3. Live goals, scorecards, and model evolution metrics.
4. Real-time adjustable parameters (interval, complexity, retries, domains, solver mode).
5. Static web UI serving.
"""

import sys
import os
import json
import time
import shutil
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional

# Ensure workspace root is on sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI, BackgroundTasks, Body, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from db.connect import get_connection
from utils.state_tracker import get_current_state, update_state
from cycle_manager import run_next_agent
from evolution.model_evolver import load_manifest, save_manifest, check_and_evolve_generation
from memory.evolutionary_memory import MEMORY_FILE
from tasks.tasks import get_task_by_id
from llm.mind_interface import get_llm_config, set_llm_config, fetch_ollama_models

app = FastAPI(title="Cognitive Reasoning Engine Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def disable_ui_caching(request: Request, call_next):
    """Prevent stale browser caching of HTML/JS/CSS pages across navigation."""
    response = await call_next(request)
    path = request.url.path.lower()
    ctype = (response.headers.get("content-type") or "").lower()
    if (
        path in ("/", "/chat", "/premise-factory", "/premise_factory")
        or path.endswith((".html", ".js", ".css"))
        or "text/html" in ctype
        or "javascript" in ctype
        or "text/css" in ctype
    ):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# Global loop controller state
class LoopController:
    def __init__(self):
        self.is_running = False
        self.interval = 2.0  # seconds between agent steps
        self.step_requested = False
        self.thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()
        self.step_count = 0
        self.completed_interactions = 0
        self.target_interactions = 0  # 0 = unlimited; > 0 auto-pauses after N completed Q&A cycles
        self.last_step_time = None
        self.params = {
            "interval": 2.0,
            "max_retries": 3,
            "min_complexity": 1,
            "max_complexity": 5,
            "solver_mode": os.getenv("SOLVER_MODE", "api"),  # 'api' (live LLM default) or 'simulated'
            "distillation_threshold": 3,
            "target_interactions": 0,
            "active_domains": ["computer_science", "physics", "math", "ethics", "logic", "biology", "legal", "general"],
        }

    def start(self, target_interactions: Optional[int] = None):
        with self.lock:
            if target_interactions is not None:
                self.target_interactions = max(0, int(target_interactions))
                self.params["target_interactions"] = self.target_interactions
            if self.target_interactions > 0 and self.completed_interactions >= self.target_interactions:
                self.completed_interactions = 0
            if not self.is_running:
                self.is_running = True
                if self.thread is None or not self.thread.is_alive():
                    self.thread = threading.Thread(target=self._loop_worker, daemon=True)
                    self.thread.start()
        target_str = f" (target: {self.target_interactions} cycles)" if self.target_interactions > 0 else " (continuous)"
        print(f"[DashboardServer] ▶️ Reasoning loop STARTED{target_str}.")

    def stop(self):
        with self.lock:
            self.is_running = False
        print("[DashboardServer] ⏸️ Reasoning loop PAUSED.")

    def step(self):
        with self.lock:
            self.step_requested = True
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._loop_worker, daemon=True)
                self.thread.start()
        print("[DashboardServer] ⏭️ Single step requested.")

    def update_params(self, new_params: Dict[str, Any]):
        with self.lock:
            for k, v in new_params.items():
                if k in self.params:
                    self.params[k] = v
            if "interval" in new_params:
                self.interval = float(new_params["interval"])
            if "solver_mode" in new_params:
                os.environ["SOLVER_MODE"] = str(new_params["solver_mode"])
            if "target_interactions" in new_params:
                self.target_interactions = max(0, int(new_params["target_interactions"] or 0))
                self.params["target_interactions"] = self.target_interactions
        print(f"[DashboardServer] ⚙️ Updated parameters: {self.params}")

    def _loop_worker(self):
        while True:
            should_run = False
            with self.lock:
                if self.is_running:
                    should_run = True
                elif self.step_requested:
                    should_run = True
                    self.step_requested = False

            if should_run:
                try:
                    pre_state = get_current_state() or {}
                    agent_about_to_run = pre_state.get("next_agent")
                    run_next_agent()
                    self.step_count += 1
                    self.last_step_time = time.time()

                    # A full Q&A interaction cycle finishes when principal_agent completes
                    if agent_about_to_run == "principal_agent":
                        with self.lock:
                            self.completed_interactions += 1
                            if self.is_running and self.target_interactions > 0 and self.completed_interactions >= self.target_interactions:
                                self.is_running = False
                                print(
                                    f"[DashboardServer] 🎯 Target reached "
                                    f"({self.completed_interactions}/{self.target_interactions} Q&A interactions). Loop auto-paused."
                                )
                except Exception as e:
                    print(f"[DashboardServer] ❌ Error in loop worker step: {e}")

                time.sleep(self.interval)
            else:
                time.sleep(0.2)

controller = LoopController()


# --- API Endpoints ---

@app.get("/api/status")
def get_full_status():
    raw_state = get_current_state() or {}
    manifest = load_manifest()

    # Active task info
    task_id = raw_state.get("current_task_id")
    current_task = None
    if task_id:
        try:
            current_task = get_task_by_id(task_id)
        except Exception:
            pass

    # Trace count
    conn = get_connection()
    stats = {}
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT COUNT(*) AS total_attempts, SUM(passed) AS successful_attempts FROM student_attempts")
        att_row = cur.fetchone() or {"total_attempts": 0, "successful_attempts": 0}
        total_att = int(att_row.get("total_attempts") or 0)
        succ_att = int(att_row.get("successful_attempts") or 0)
        accuracy = (float(succ_att) / float(total_att) * 100.0) if total_att > 0 else 0.0

        cur.execute("SELECT COUNT(*) AS total_staged FROM distillation_dataset WHERE test_result = 'pass'")
        d_row = cur.fetchone() or {"total_staged": 0}
        total_staged = int(d_row.get("total_staged") or 0)

    stats = {
        "total_attempts": total_att,
        "successful_attempts": succ_att,
        "accuracy": round(accuracy, 1),
        "verified_traces": total_staged,
    }

    # Evolved exemplars count
    exemplar_count = 0
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                mem = json.load(f)
                exemplar_count = sum(len(v) for v in mem.values())
        except Exception:
            pass
    stats["evolved_exemplars"] = exemplar_count

    return {
        "loop": {
            "is_running": controller.is_running,
            "interval": controller.interval,
            "step_count": controller.step_count,
            "completed_interactions": controller.completed_interactions,
            "target_interactions": controller.target_interactions,
            "params": controller.params,
        },
        "system_state": raw_state,
        "current_task": current_task,
        "model_generation": {
            "active": manifest.get("current_generation"),
            "generation_number": manifest.get("generation_number", 0),
            "history": manifest.get("history", [])
        },
        "llm": get_llm_config(),
        "scorecard": stats
    }


@app.post("/api/loop/start")
def start_loop(payload: Optional[Dict[str, Any]] = Body(default=None)):
    target = None
    if isinstance(payload, dict) and "target_interactions" in payload and payload["target_interactions"] is not None:
        target = max(0, int(payload["target_interactions"]))
    controller.start(target_interactions=target)
    return {
        "status": "started",
        "is_running": controller.is_running,
        "target_interactions": controller.target_interactions,
        "completed_interactions": controller.completed_interactions,
    }


@app.post("/api/loop/stop")
def stop_loop():
    controller.stop()
    return {"status": "stopped", "is_running": controller.is_running}


@app.post("/api/loop/step")
def step_loop():
    controller.step()
    return {"status": "step_triggered"}


@app.post("/api/loop/reset")
def reset_loop():
    import uuid
    new_cycle_id = str(uuid.uuid4())
    controller.completed_interactions = 0
    update_state(cycle_id=new_cycle_id, task_id=None, next_agent="teacher_agent", mode="idle")
    return {"status": "reset", "new_cycle_id": new_cycle_id}


@app.post("/api/metrics/reset")
def reset_metrics():
    """
    Resets performance telemetry to a clean baseline:
    - Backs up current student_attempts to student_attempts_dev_backup
    - Wipes student_attempts, task_performance, reasoning_evolution, and task_queue
    - Resets current cycle state
    """
    conn = get_connection()
    with conn.cursor() as cur:
        # Create backup of current dev attempts
        try:
            cur.execute("CREATE TABLE IF NOT EXISTS student_attempts_dev_backup LIKE student_attempts")
            cur.execute("INSERT INTO student_attempts_dev_backup SELECT * FROM student_attempts")
        except Exception:
            try:
                cur.execute("CREATE TABLE IF NOT EXISTS student_attempts_dev_backup AS SELECT * FROM student_attempts")
                cur.execute("INSERT INTO student_attempts_dev_backup SELECT * FROM student_attempts")
            except Exception:
                pass

        # Clear telemetry tables
        cur.execute("DELETE FROM student_attempts")
        try:
            cur.execute("DELETE FROM task_performance")
        except Exception:
            pass
        try:
            cur.execute("DELETE FROM reasoning_evolution")
        except Exception:
            pass
        try:
            cur.execute("DELETE FROM task_queue")
        except Exception:
            pass

        conn.commit()

    import uuid
    new_cycle_id = str(uuid.uuid4())
    update_state(cycle_id=new_cycle_id, task_id=None, next_agent="teacher_agent", mode="idle")

    return {
        "status": "metrics_reset",
        "message": "Performance metrics and attempts reset to clean baseline (backup saved to student_attempts_dev_backup).",
        "new_cycle_id": new_cycle_id
    }


PURGEABLE_DB_TABLES = [
    "student_attempts",
    "student_attempts_dev_backup",
    "distillation_dataset",
    "task_queue",
    "tester_log",
    "cycle_log",
    "reflection_log",
    "agent_trace_log",
    "agent_tasks",
    "task_performance",
    "reasoning_evolution",
    "curriculum_targets",
    "complexity_targets",
    "principal_decisions",
    "tool_reflections",
]


def _dir_stats(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"exists": False, "items": 0, "size_mb": 0.0}
    total_bytes = 0
    file_count = 0
    for p in path.rglob("*"):
        if p.is_file():
            file_count += 1
            try:
                total_bytes += p.stat().st_size
            except OSError:
                pass
    top_entries = len(list(path.iterdir()))
    return {
        "exists": True,
        "entries": top_entries,
        "files": file_count,
        "size_mb": round(total_bytes / (1024 * 1024), 2),
    }


def _dataset_files_to_purge() -> List[Path]:
    datasets_dir = ROOT_DIR / "datasets"
    if not datasets_dir.exists():
        return []
    out: List[Path] = []
    for ext in ("*.jsonl", "*.json", "*.csv", "*.parquet"):
        out.extend(datasets_dir.glob(ext))
    return sorted(set(out))


@app.get("/api/system/purge-preview")
def get_purge_preview():
    """Returns a live inventory of all collected data, distilled files, LoRA checkpoints, and exports that a full wipe will remove."""
    db_counts: Dict[str, int] = {}
    total_db_rows = 0
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            for tbl in PURGEABLE_DB_TABLES:
                try:
                    cur.execute(f"SELECT COUNT(*) AS cnt FROM {tbl}")
                    row = cur.fetchone()
                    cnt = int(row["cnt"] if isinstance(row, dict) else row[0]) if row else 0
                except Exception:
                    cnt = 0
                if cnt > 0:
                    db_counts[tbl] = cnt
                    total_db_rows += cnt
    finally:
        try:
            conn.close()
        except Exception:
            pass

    dataset_files = _dataset_files_to_purge()
    dataset_bytes = sum((f.stat().st_size for f in dataset_files if f.exists()), 0)

    mem_files = [
        ROOT_DIR / "memory" / "evolutionary_exemplars.json",
        ROOT_DIR / "memory" / "task_buffers.json",
    ]
    existing_mem = [f.name for f in mem_files if f.exists()]

    checkpoints_stats = _dir_stats(ROOT_DIR / "evolution" / "checkpoints")
    exports_stats = _dir_stats(ROOT_DIR / "evolution" / "exports")

    evo_artifacts = []
    for rel in ("evolution/generation_manifest.json", "evolution/Modelfile", "evolution/train_lora.py"):
        if (ROOT_DIR / rel).exists():
            evo_artifacts.append(rel)

    manifest = load_manifest()

    return {
        "current_generation": manifest.get("current_generation", "Mind-Gen-0"),
        "db_tables": db_counts,
        "total_db_rows": total_db_rows,
        "dataset_files": [f.name for f in dataset_files],
        "dataset_size_mb": round(dataset_bytes / (1024 * 1024), 2),
        "memory_files": existing_mem,
        "checkpoints": checkpoints_stats,
        "exports": exports_stats,
        "evolution_artifacts": evo_artifacts,
        "preserved": [
            ".env (API keys & LLM settings)",
            "evolution/llama.cpp/ (GGUF conversion tools)",
            "All 12 reasoning types, 8 curriculum domains & 4 active tools",
            "Source code & Premise Factory workbench",
        ],
    }


@app.post("/api/system/purge-all")
def purge_all_collected_data(payload: Dict[str, Any] = Body(...)):
    """
    Permanent factory wipe of all collected Q&As, telemetry, distilled datasets,
    evolutionary memory, generation history, trained LoRA checkpoints, and
    (optionally) exported bundles. Requires `{"confirm": "PURGE"}`.
    Preserves `.env`, `evolution/llama.cpp/`, core reference tables, and source code.
    """
    confirm = str(payload.get("confirm", "")).strip()
    if confirm != "PURGE":
        return JSONResponse(
            status_code=400,
            content={"error": "Confirmation required: send {\"confirm\": \"PURGE\"} to execute full data & LoRA wipe."},
        )

    include_exports = bool(payload.get("include_exports", True))

    # 1. Immediately pause the loop so no background step writes during wipe
    controller.stop()
    controller.completed_interactions = 0

    summary: Dict[str, Any] = {
        "db_rows_deleted": 0,
        "db_tables_cleared": [],
        "dataset_files_removed": [],
        "memory_files_removed": [],
        "checkpoints_removed": 0,
        "exports_removed": 0,
        "evolution_artifacts_removed": [],
        "errors": [],
    }

    # 2. Clear all collected/distilled/runtime DB tables (preserve reasoning_types, curriculum_domains, tool_registry, generators)
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            for tbl in PURGEABLE_DB_TABLES:
                try:
                    cur.execute(f"SELECT COUNT(*) AS cnt FROM {tbl}")
                    row = cur.fetchone()
                    cnt = int(row["cnt"] if isinstance(row, dict) else row[0]) if row else 0
                    cur.execute(f"DELETE FROM {tbl}")
                    summary["db_rows_deleted"] += cnt
                    if cnt > 0:
                        summary["db_tables_cleared"].append(f"{tbl} ({cnt})")
                except Exception:
                    pass
            conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    # 3. Remove generated dataset JSONLs / CSVs / Parquets (keep any .py scripts)
    for f in _dataset_files_to_purge():
        try:
            f.unlink()
            summary["dataset_files_removed"].append(f.name)
        except Exception as e:
            summary["errors"].append(f"datasets/{f.name}: {e}")

    # 4. Remove evolutionary memory caches
    for mem_path in (
        ROOT_DIR / "memory" / "evolutionary_exemplars.json",
        ROOT_DIR / "memory" / "task_buffers.json",
    ):
        if mem_path.exists():
            try:
                mem_path.unlink()
                summary["memory_files_removed"].append(mem_path.name)
            except Exception as e:
                summary["errors"].append(f"memory/{mem_path.name}: {e}")

    # 5. Remove all trained LoRA checkpoints & step snapshots under evolution/checkpoints/
    checkpoints_dir = ROOT_DIR / "evolution" / "checkpoints"
    if checkpoints_dir.exists():
        for entry in list(checkpoints_dir.iterdir()):
            try:
                if entry.is_dir():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
                summary["checkpoints_removed"] += 1
            except Exception as e:
                summary["errors"].append(f"evolution/checkpoints/{entry.name}: {e}")

    # 6. Optionally remove exported model bundles under evolution/exports/
    if include_exports:
        exports_dir = ROOT_DIR / "evolution" / "exports"
        if exports_dir.exists():
            for entry in list(exports_dir.iterdir()):
                try:
                    if entry.is_dir():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
                    summary["exports_removed"] += 1
                except Exception as e:
                    summary["errors"].append(f"evolution/exports/{entry.name}: {e}")

    # 7. Reset generation manifest to clean Mind-Gen-0 and remove auto-generated Modelfile / train_lora.py
    for rel in ("evolution/Modelfile", "evolution/train_lora.py"):
        p = ROOT_DIR / rel
        if p.exists():
            try:
                p.unlink()
                summary["evolution_artifacts_removed"].append(rel)
            except Exception as e:
                summary["errors"].append(f"{rel}: {e}")

    try:
        save_manifest({
            "current_generation": "Mind-Gen-0",
            "generation_number": 0,
            "history": [],
        })
        summary["evolution_artifacts_removed"].append("evolution/generation_manifest.json (reset to Mind-Gen-0)")
    except Exception as e:
        summary["errors"].append(f"generation_manifest.json: {e}")

    # 8. Reset system_state to a brand-new cycle starting cleanly with teacher_agent
    import uuid
    new_cycle_id = str(uuid.uuid4())
    update_state(cycle_id=new_cycle_id, task_id=None, next_agent="teacher_agent", mode="idle")

    print(
        f"[DashboardServer] 🧨 FULL PURGE COMPLETE: {summary['db_rows_deleted']} DB rows, "
        f"{len(summary['dataset_files_removed'])} dataset file(s), "
        f"{summary['checkpoints_removed']} LoRA checkpoint dir(s), "
        f"{summary['exports_removed']} export bundle(s). Reset to Mind-Gen-0."
    )

    return {
        "status": "purged",
        "generation": "Mind-Gen-0",
        "new_cycle_id": new_cycle_id,
        "summary": summary,
    }


@app.post("/api/params")
def update_parameters(payload: Dict[str, Any] = Body(...)):
    controller.update_params(payload)
    return {"status": "updated", "params": controller.params}


# --- LLM Provider & Model Management Endpoints ---

@app.get("/api/llm/config")
def get_current_llm_config():
    """Retrieve active LLM provider, model, and connectivity settings."""
    return get_llm_config()


@app.post("/api/llm/config")
def update_llm_configuration(payload: Dict[str, Any] = Body(...)):
    """Update active LLM provider, model, credentials, and persist to .env."""
    persist = bool(payload.get("persist", True))
    updated = set_llm_config(payload, persist_to_env=persist)
    # Also sync controller solver_mode
    controller.params["solver_mode"] = updated.get("provider", "ollama")
    return {"status": "updated", "config": updated}


@app.get("/api/llm/ollama/models")
def get_ollama_models(base_url: Optional[str] = None):
    """Probe local or remote Ollama server and list available models."""
    return fetch_ollama_models(base_url)


@app.get("/api/traces")
def get_traces(limit: int = 50):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT id, cycle_id, agent_name, phase, message, created_at
            FROM agent_trace_log
            ORDER BY id DESC
            LIMIT %s
        """, (limit,))
        rows = cur.fetchall() or []
        # Return in chronological order
        rows.reverse()
        return rows


@app.get("/api/tasks/recent")
def get_recent_tasks(limit: int = 10):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT task_id, cycle_id, reasoning_type, reasoning_subtype, domain,
                   input, expected_output, student_output, student_reasoning,
                   status, retry_count, complexity_score, created_at
            FROM task_queue
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))
        return cur.fetchall() or []


@app.get("/api/performance")
def get_performance_breakdown():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        # By reasoning type
        cur.execute("""
            SELECT reasoning_type,
                   COUNT(*) AS total,
                   SUM(passed) AS correct,
                   ROUND(SUM(passed) * 100.0 / COUNT(*), 1) AS accuracy
            FROM student_attempts
            WHERE reasoning_type IS NOT NULL
            GROUP BY reasoning_type
            ORDER BY total DESC
        """)
        by_type = cur.fetchall() or []

        # By domain
        cur.execute("""
            SELECT domain,
                   COUNT(*) AS total,
                   SUM(passed) AS correct,
                   ROUND(SUM(passed) * 100.0 / COUNT(*), 1) AS accuracy
            FROM student_attempts
            WHERE domain IS NOT NULL
            GROUP BY domain
            ORDER BY total DESC
        """)
        by_domain = cur.fetchall() or []

        for r in by_type:
            r["correct"] = int(r.get("correct") or 0)
            r["accuracy"] = float(r.get("accuracy") or 0.0)

        for r in by_domain:
            r["correct"] = int(r.get("correct") or 0)
            r["accuracy"] = float(r.get("accuracy") or 0.0)

        # Active tools
        cur.execute("SELECT name, description, active FROM tool_registry ORDER BY name")
        tools = cur.fetchall() or []

        return {
            "by_reasoning_type": by_type,
            "by_domain": by_domain,
            "tools": tools
        }


# --- Cognitive Chat Reasoning Endpoints ---
from llm.chat_solver import solve_inquiry, MODALITIES

@app.get("/chat")
def serve_chat_page():
    return FileResponse(WEB_DIR / "chat.html")

@app.get("/api/chat/modalities")
def get_chat_modalities():
    return {"modalities": MODALITIES}


@app.get("/api/chat/context")
def get_chat_context():
    """
    Returns live Chat context: available Ollama models, whether an evolved
    `mind-reasoner` model is registered, current generation, and live
    in-context evolutionary memory counts.
    """
    manifest = load_manifest()
    active_gen = manifest.get("current_generation", "Mind-Gen-0")
    gen_num = int(manifest.get("generation_number", 0) or 0)

    exemplar_count = 0
    categories_count = 0
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                mem = json.load(f)
                if isinstance(mem, dict):
                    categories_count = len(mem)
                    exemplar_count = sum(len(v) for v in mem.values() if isinstance(v, list))
        except Exception:
            pass

    cfg = get_llm_config()
    ollama_info = fetch_ollama_models(cfg.get("ollama_base_url"))
    models = ollama_info.get("models", []) if ollama_info.get("connected") else []

    evolved_tags = [m for m in models if "mind-reasoner" in m.lower()]
    has_evolved_model = len(evolved_tags) > 0
    configured_model = cfg.get("model") or "deepseek-r1:14b"

    if has_evolved_model:
        recommended_model = "mind-reasoner:latest" if "mind-reasoner:latest" in models else evolved_tags[0]
    elif configured_model in models:
        recommended_model = configured_model
    elif models:
        recommended_model = models[0]
    else:
        recommended_model = configured_model

    return {
        "active_generation": active_gen,
        "generation_number": gen_num,
        "evolved_exemplars_count": exemplar_count,
        "evolved_categories_count": categories_count,
        "ollama_connected": bool(ollama_info.get("connected")),
        "ollama_url": ollama_info.get("url") or cfg.get("ollama_base_url"),
        "ollama_models": models,
        "evolved_models": evolved_tags,
        "has_evolved_model": has_evolved_model,
        "recommended_model": recommended_model,
        "fallback_base_model": configured_model,
    }


@app.post("/api/chat/solve")
def solve_chat_problem(payload: Dict[str, Any] = Body(...)):
    question = payload.get("question", "").strip()
    reasoning_type = payload.get("reasoning_type", "auto")
    domain = payload.get("domain", "general")
    model = payload.get("model", "mind-reasoner:latest")
    use_evolved_memory = bool(payload.get("use_evolved_memory", True))

    if not question:
        return JSONResponse(status_code=400, content={"error": "Question cannot be empty."})

    result = solve_inquiry(
        question=question,
        reasoning_type=reasoning_type,
        domain=domain,
        model=model,
        use_evolved_memory=use_evolved_memory,
    )
    return result


# --- Persistent UI Page State (Survives Navigation Across /, /chat, /premise-factory) ---
UI_STATE_FILE = ROOT_DIR / "db" / "ui_state.json"
_UI_STATE_LOCK = threading.Lock()
_ALLOWED_UI_STATE_KEYS = {"chat", "premise_factory", "chat_handoff"}


def _load_ui_state_store() -> Dict[str, Any]:
    if UI_STATE_FILE.exists():
        try:
            with open(UI_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def _save_ui_state_store(store: Dict[str, Any]) -> None:
    try:
        UI_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(UI_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(store, f, ensure_ascii=False)
    except Exception as e:
        print(f"[DashboardServer] ⚠️ Failed saving UI state: {e}")


@app.get("/api/ui-state/{page_key}")
def get_ui_state(page_key: str):
    if page_key not in _ALLOWED_UI_STATE_KEYS:
        return JSONResponse(status_code=400, content={"error": "Unsupported state key."})
    with _UI_STATE_LOCK:
        store = _load_ui_state_store()
        return {"page": page_key, "state": store.get(page_key)}


@app.post("/api/ui-state/{page_key}")
def save_ui_state(page_key: str, payload: Dict[str, Any] = Body(...)):
    if page_key not in _ALLOWED_UI_STATE_KEYS:
        return JSONResponse(status_code=400, content={"error": "Unsupported state key."})
    with _UI_STATE_LOCK:
        store = _load_ui_state_store()
        store[page_key] = payload
        _save_ui_state_store(store)
    return {"status": "saved", "page": page_key}


@app.delete("/api/ui-state/{page_key}")
def delete_ui_state(page_key: str):
    if page_key not in _ALLOWED_UI_STATE_KEYS:
        return JSONResponse(status_code=400, content={"error": "Unsupported state key."})
    with _UI_STATE_LOCK:
        store = _load_ui_state_store()
        store.pop(page_key, None)
        _save_ui_state_store(store)
    return {"status": "cleared", "page": page_key}


# --- Model Export & Packaging Endpoints (Ollama / Hugging Face / GGUF) ---
from evolution.export_model import (
    ExportConfig,
    export_job_manager,
    inspect_export_environment,
    list_existing_exports,
    save_hf_token_to_env,
    setup_job_manager,
    verify_publish_credentials,
)


@app.get("/api/evolution/export/info")
def get_model_export_info():
    """Inspect current generation, trained LoRA adapters, GGUF/Ollama/HF readiness, and past exports."""
    return inspect_export_environment()


@app.post("/api/evolution/export/save-hf-token")
def save_export_hf_token(payload: Dict[str, Any] = Body(...)):
    """Saves `HF_API_TOKEN` safely to `.env` without returning the raw token."""
    token = str(payload.get("hf_api_token") or "").strip()
    if not token:
        return JSONResponse(status_code=400, content={"status": "error", "error": "Hugging Face token cannot be empty."})
    try:
        return save_hf_token_to_env(token)
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)})


@app.post("/api/evolution/export/verify-credentials")
def verify_export_credentials(payload: Dict[str, Any] = Body(...)):
    """Runs live pre-flight verification ONLY for the selected publishing target(s)."""
    check_hf = bool(payload.get("check_hf", False))
    check_ollama = bool(payload.get("check_ollama", False))
    hf_repo_id = str(payload.get("hf_repo_id") or "").strip()
    ollama_tag = str(payload.get("ollama_tag") or "").strip()
    hf_token = str(payload.get("hf_api_token") or "").strip()
    save_token = bool(payload.get("save_hf_token", False))

    if save_token and hf_token:
        try:
            save_hf_token_to_env(hf_token)
        except Exception as e:
            return JSONResponse(status_code=500, content={"status": "error", "error": f"Failed saving HF token: {e}"})

    return verify_publish_credentials(
        check_hf=check_hf,
        check_ollama=check_ollama,
        hf_repo_id=hf_repo_id,
        ollama_tag=ollama_tag,
        hf_token_override=hf_token,
    )


@app.post("/api/evolution/export/run")
def start_model_export(payload: Dict[str, Any] = Body(...)):
    """Starts an asynchronous model export job (Bundle, LoRA Merge, or Full GGUF + Ollama/HF)."""
    try:
        inline_hf_token = str(payload.get("hf_api_token") or "").strip()
        if inline_hf_token and bool(payload.get("save_hf_token", True)):
            save_hf_token_to_env(inline_hf_token)

        cfg = ExportConfig(
            export_mode=str(payload.get("export_mode") or "bundle"),
            profile=str(payload.get("profile") or "reasoning"),
            adapter_path=str(payload.get("adapter_path") or ""),
            base_model_hf=str(payload.get("base_model_hf") or "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B"),
            base_model_ollama=str(payload.get("base_model_ollama") or "deepseek-r1:14b"),
            export_name=str(payload.get("export_name") or ""),
            ollama_tag=str(payload.get("ollama_tag") or "mind-reasoner:latest"),
            hf_repo_id=str(payload.get("hf_repo_id") or ""),
            quantization=str(payload.get("quantization") or "Q4_K_M"),
            temperature=float(payload.get("temperature", 0.2)),
            top_p=float(payload.get("top_p", 0.95)),
            top_k=int(payload.get("top_k", 40)),
            num_ctx=int(payload.get("num_ctx", 8192)),
            license_id=str(payload.get("license_id") or "agpl-3.0"),
            llama_cpp_dir=str(payload.get("llama_cpp_dir") or ""),
            fix_modelfile_adapter=bool(payload.get("fix_modelfile_adapter", True)),
            include_adapter=bool(payload.get("include_adapter", True)),
            include_dataset=bool(payload.get("include_dataset", False)),
            run_ollama_create=bool(payload.get("run_ollama_create", False)),
            push_to_ollama=bool(payload.get("push_to_ollama", False)),
            push_to_hf=bool(payload.get("push_to_hf", False)),
            hf_private=bool(payload.get("hf_private", False)),
            keep_f16_gguf=bool(payload.get("keep_f16_gguf", False)),
        )
        return export_job_manager.start_job(cfg)
    except Exception as e:
        return JSONResponse(status_code=400, content={"status": "error", "error": str(e)})


@app.get("/api/evolution/export/status")
@app.get("/api/evolution/export/status/{job_id}")
def get_model_export_status(job_id: Optional[str] = None):
    """Returns live progress, logs, and generated publish commands for an export job."""
    job = export_job_manager.get_job(job_id)
    if not job:
        return {"status": "idle", "existing_exports": list_existing_exports()}
    if job.get("status") in ("completed", "failed"):
        job["existing_exports"] = list_existing_exports()
    return job


@app.post("/api/evolution/setup/run")
def run_evolution_setup_shortcut(payload: Dict[str, Any] = Body(...)):
    """Starts one of the Export modal quick-setup shortcuts: install_ml | install_llama_cpp | train_lora."""
    action = str(payload.get("action") or "").strip().lower()
    try:
        return setup_job_manager.start_job(action, payload)
    except Exception as e:
        return JSONResponse(status_code=400, content={"status": "error", "error": str(e)})


@app.get("/api/evolution/setup/status")
@app.get("/api/evolution/setup/status/{job_id}")
def get_evolution_setup_status(job_id: Optional[str] = None):
    """Returns live progress and terminal logs for an active setup/training shortcut job."""
    job = setup_job_manager.get_job(job_id)
    if not job:
        return {"status": "idle"}
    if job.get("status") in ("completed", "failed", "cancelled"):
        job["env_info"] = inspect_export_environment()
    return job


@app.post("/api/evolution/setup/cancel/{job_id}")
def cancel_evolution_setup_job(job_id: str):
    """Terminates a running setup or LoRA training job."""
    return setup_job_manager.cancel_job(job_id)


# --- Premise Factory Routes ---
from premise_factory.router import router as premise_factory_router
app.include_router(premise_factory_router)


# --- Static UI Mount ---
WEB_DIR = Path(__file__).resolve().parent

@app.get("/")
def serve_index():
    return FileResponse(WEB_DIR / "index.html")

app.mount("/", StaticFiles(directory=str(WEB_DIR)), name="static")


def kill_port_occupant(port: int = 3080):
    """If port is already in use by another process on Windows, terminate it to prevent Errno 10048."""
    import subprocess
    try:
        output = subprocess.check_output(f"netstat -ano", shell=True, text=True, stderr=subprocess.DEVNULL)
        current_pid = os.getpid()
        for line in output.strip().splitlines():
            parts = line.strip().split()
            # Expecting format: TCP 127.0.0.1:3080 0.0.0.0:0 LISTENING <PID>
            if len(parts) >= 5 and f":{port}" in parts[1] and "LISTENING" in parts[3].upper():
                try:
                    pid = int(parts[-1])
                    if pid != current_pid and pid > 0:
                        subprocess.run(f"taskkill /F /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        time.sleep(0.5)
                except ValueError:
                    continue
    except Exception:
        pass


def start_server(host="127.0.0.1", port=3080):
    kill_port_occupant(port)
    print(f"🚀 Starting Cognitive Dashboard on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    start_server()
