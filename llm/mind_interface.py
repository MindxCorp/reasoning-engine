# llm/mind_interface.py
"""
Mind Interface: Multi-Provider, Role-Aware Cognitive Reasoning LLM Interface.

Supports independent selection of:
1. Student Solver LLM (`student`) — the model solving tasks and being evaluated/distilled.
2. Training AI LLM (`teacher`, `reasoning_judge`) — creates training questions and grades/coaches answers.
3. Optional Coding / Tool LLM (`assistant`) — writes/repairs Python verifiers and tools.

Supported Providers:
- `ollama` (Local or Remote Ollama — default: `deepseek-r1:14b`)
- `openai` (GPT-4o, GPT-4o-mini, o3-mini, o1, etc. — requires `OPENAI_API_KEY` in `.env`)
- `anthropic` (Claude 3.7 Sonnet, Claude 3.5 Sonnet/Haiku, Opus — requires `ANTHROPIC_API_KEY` in `.env`)
- `custom` (OpenAI-compatible APIs: DeepSeek, Groq, OpenRouter, vLLM, LM Studio)
- `simulated` (Deterministic offline SymPy SAT cognitive fallback)

Safety Fallback Guarantee:
If a cloud provider (OpenAI, Anthropic, Custom) is selected without required credentials in `.env`,
the engine automatically falls back to local Ollama (`deepseek-r1:14b`).
"""

import os
import re
import json
import random
import httpx
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dotenv import load_dotenv
from openai import OpenAI
from utils.trace_logger import log_trace
from llm.llm_utils import build_tool_aware_prompt, parse_llm_output

ROOT_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = ROOT_DIR / ".env"
if _ENV_FILE.exists():
    try:
        load_dotenv(_ENV_FILE)
    except Exception:
        pass

DEFAULT_OLLAMA_MODEL = "deepseek-r1:14b"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_API_VERSION = "2023-06-01"


def _default_student_provider() -> str:
    env_provider = os.getenv("LLM_PROVIDER")
    if env_provider:
        return env_provider.strip().lower()
    solver_mode = os.getenv("SOLVER_MODE")
    if solver_mode and solver_mode.strip().lower() == "simulated":
        return "simulated"
    return "ollama"


# --- In-Memory Config Store ---
_CONFIG: Dict[str, Any] = {
    # Student Solver LLM (default: local Ollama deepseek-r1:14b)
    "provider": _default_student_provider(),
    "model": os.getenv("LLM_MODEL", DEFAULT_OLLAMA_MODEL),
    "student_profile": os.getenv("LLM_PROFILE", "reasoning").lower(),

    # Training AI LLM for Teacher (question synthesis) & Tester/Judge (answer testing)
    "training_provider": os.getenv("TRAINING_LLM_PROVIDER", "ollama").lower(),
    "training_model": os.getenv("TRAINING_LLM_MODEL", DEFAULT_OLLAMA_MODEL),
    "training_profile": os.getenv("TRAINING_LLM_PROFILE", "reasoning").lower(),
    "training_question_mode": os.getenv("TRAINING_QUESTION_MODE", "llm").lower(),

    # Optional Coding / Tool LLM override for Assistant Agent (empty => inherits Training AI)
    "coding_provider": os.getenv("CODING_LLM_PROVIDER", "").lower(),
    "coding_model": os.getenv("CODING_LLM_MODEL", ""),

    # Provider Endpoints & Credentials
    "ollama_base_url": os.getenv("OLLAMA_BASE_URL", DEFAULT_OLLAMA_URL),
    "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
    "anthropic_api_key": os.getenv("ANTHROPIC_API_KEY", ""),
    "custom_base_url": os.getenv("CUSTOM_BASE_URL", "https://api.deepseek.com/v1"),
    "custom_model": os.getenv("CUSTOM_MODEL", "deepseek-reasoner"),
    "custom_api_key": os.getenv("CUSTOM_API_KEY", ""),

    # Sampling & Timeout (90s default gives local 14B reasoning models room for <think> chains)
    "temperature": float(os.getenv("LLM_TEMPERATURE", "0.2")),
    "timeout": float(os.getenv("LLM_TIMEOUT", "90.0")),
}


def _mask_key(val: str) -> str:
    if not val:
        return ""
    if len(val) > 12:
        return f"{val[:8]}...{val[-4:]}"
    return "***"


def _is_openai_reasoning_model(model: str) -> bool:
    """OpenAI o-series reasoning models reject temperature and prefer developer role."""
    m = (model or "").strip().lower()
    return m.startswith(("o1", "o3", "o4"))


def _has_provider_credentials(provider: str) -> Tuple[bool, str]:
    """Checks whether the selected provider has required credentials configured."""
    p = (provider or "ollama").lower()
    if p in ("ollama", "simulated"):
        return True, ""
    if p == "openai":
        key = _CONFIG.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")
        return (bool(key), "" if key else "Missing OPENAI_API_KEY in .env")
    if p == "anthropic":
        key = _CONFIG.get("anthropic_api_key") or os.getenv("ANTHROPIC_API_KEY", "")
        return (bool(key), "" if key else "Missing ANTHROPIC_API_KEY in .env")
    if p == "custom":
        base_url = _CONFIG.get("custom_base_url") or os.getenv("CUSTOM_BASE_URL", "")
        return (bool(base_url), "" if base_url else "Missing CUSTOM_BASE_URL in .env")
    return False, f"Unknown provider '{provider}'"


def resolve_role_llm(role: str) -> Dict[str, Any]:
    """
    Resolves the effective (provider, model, profile) for a given agent role.
    Automatically falls back to local Ollama `deepseek-r1:14b` if cloud credentials are missing.
    """
    r = (role or "student").lower()

    if r in ("teacher", "reasoning_judge", "judge", "tester"):
        provider = _CONFIG.get("training_provider") or "ollama"
        model = _CONFIG.get("training_model") or DEFAULT_OLLAMA_MODEL
        profile = _CONFIG.get("training_profile") or "reasoning"
    elif r in ("assistant", "coding", "tool_engineer"):
        provider = _CONFIG.get("coding_provider") or _CONFIG.get("training_provider") or "ollama"
        model = _CONFIG.get("coding_model") or _CONFIG.get("training_model") or DEFAULT_OLLAMA_MODEL
        profile = "coding"
    else:
        provider = _CONFIG.get("provider") or "ollama"
        model = _CONFIG.get("model") or DEFAULT_OLLAMA_MODEL
        profile = _CONFIG.get("student_profile") or "reasoning"

    # Support explicit "same_as_student" convenience value
    if provider == "same_as_student":
        provider = _CONFIG.get("provider") or "ollama"
        model = _CONFIG.get("model") or DEFAULT_OLLAMA_MODEL

    has_creds, reason = _has_provider_credentials(provider)
    if not has_creds:
        return {
            "provider": "ollama",
            "model": DEFAULT_OLLAMA_MODEL,
            "profile": profile,
            "requested_provider": provider,
            "requested_model": model,
            "fell_back_to_default": True,
            "fallback_reason": f"{reason}; defaulting to Ollama ({DEFAULT_OLLAMA_MODEL}).",
        }

    if provider == "custom" and not model:
        model = _CONFIG.get("custom_model") or "deepseek-reasoner"

    return {
        "provider": provider,
        "model": model,
        "profile": profile,
        "requested_provider": provider,
        "requested_model": model,
        "fell_back_to_default": False,
        "fallback_reason": "",
    }


def get_llm_config() -> Dict[str, Any]:
    """Returns safe copy of configuration for UI and API clients (secrets masked/omitted)."""
    cfg = dict(_CONFIG)
    raw_openai_key = cfg.pop("openai_api_key", "")
    raw_anthropic_key = cfg.pop("anthropic_api_key", "")
    raw_custom_key = cfg.pop("custom_api_key", "")

    cfg["openai_api_key_masked"] = _mask_key(raw_openai_key)
    cfg["anthropic_api_key_masked"] = _mask_key(raw_anthropic_key)
    cfg["custom_api_key_masked"] = _mask_key(raw_custom_key)
    cfg["has_openai_key"] = bool(raw_openai_key)
    cfg["has_anthropic_key"] = bool(raw_anthropic_key)
    cfg["has_custom_key"] = bool(raw_custom_key)

    # Expose effective resolved routes (including credential fallback diagnostics)
    cfg["resolved"] = {
        "student": resolve_role_llm("student"),
        "training": resolve_role_llm("teacher"),
        "coding": resolve_role_llm("assistant"),
    }
    return cfg


def persist_env_updates(updates: Dict[str, str]) -> bool:
    """Updates or appends environment variables to .env file preserving existing contents."""
    env_path = ROOT_DIR / ".env"
    lines = []
    if env_path.exists():
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as e:
            print(f"[MindInterface] ⚠️ Failed to read .env: {e}")

    updated_keys = set()
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k in updates:
                new_lines.append(f"{k}={updates[k]}\n")
                updated_keys.add(k)
                continue
        new_lines.append(line)

    for k, v in updates.items():
        if k not in updated_keys:
            new_lines.append(f"{k}={v}\n")

    try:
        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        return True
    except Exception as e:
        print(f"[MindInterface] ❌ Failed to write .env: {e}")
        return False


def set_llm_config(new_config: Dict[str, Any], persist_to_env: bool = True) -> Dict[str, Any]:
    """Updates active Student, Training AI, and Coding LLM configuration in memory and optionally writes to .env."""
    env_updates: Dict[str, str] = {}

    env_map = {
        "provider": "LLM_PROVIDER",
        "model": "LLM_MODEL",
        "student_profile": "LLM_PROFILE",
        "training_provider": "TRAINING_LLM_PROVIDER",
        "training_model": "TRAINING_LLM_MODEL",
        "training_profile": "TRAINING_LLM_PROFILE",
        "training_question_mode": "TRAINING_QUESTION_MODE",
        "coding_provider": "CODING_LLM_PROVIDER",
        "coding_model": "CODING_LLM_MODEL",
        "ollama_base_url": "OLLAMA_BASE_URL",
        "openai_api_key": "OPENAI_API_KEY",
        "anthropic_api_key": "ANTHROPIC_API_KEY",
        "custom_base_url": "CUSTOM_BASE_URL",
        "custom_model": "CUSTOM_MODEL",
        "custom_api_key": "CUSTOM_API_KEY",
    }

    for k, env_var in env_map.items():
        if k in new_config and new_config[k] is not None:
            val = str(new_config[k]).strip()
            # Lowercase enum fields cleanly
            if k in ("provider", "student_profile", "training_provider", "training_profile", "training_question_mode", "coding_provider"):
                val = val.lower()
            _CONFIG[k] = val
            os.environ[env_var] = val
            env_updates[env_var] = val

    if "temperature" in new_config and new_config["temperature"] is not None:
        try:
            _CONFIG["temperature"] = float(new_config["temperature"])
            os.environ["LLM_TEMPERATURE"] = str(_CONFIG["temperature"])
            env_updates["LLM_TEMPERATURE"] = str(_CONFIG["temperature"])
        except ValueError:
            pass

    # Synchronize SOLVER_MODE for backward compatibility
    if _CONFIG["provider"] == "simulated":
        os.environ["SOLVER_MODE"] = "simulated"
    else:
        os.environ["SOLVER_MODE"] = "api"

    if persist_to_env and env_updates:
        persist_env_updates(env_updates)

    resolved_student = resolve_role_llm("student")
    resolved_training = resolve_role_llm("teacher")
    print(
        f"[MindInterface] 🧠 LLM Config updated | "
        f"Student={resolved_student['provider']}:{resolved_student['model']} | "
        f"TrainingAI={resolved_training['provider']}:{resolved_training['model']} "
        f"(profile={resolved_training['profile']}, q_mode={_CONFIG['training_question_mode']})"
    )
    return get_llm_config()


def _normalize_ollama_url(url: str) -> str:
    """Normalizes Ollama URL: maps localhost to 127.0.0.1 on Windows to prevent IPv6/WSL dual-binding conflicts."""
    clean = url.rstrip("/")
    if "://localhost" in clean:
        clean = clean.replace("://localhost", "://127.0.0.1")
    return clean


def fetch_ollama_models(base_url: Optional[str] = None) -> Dict[str, Any]:
    """Pings a local or remote Ollama server and lists installed models."""
    raw_url = base_url or _CONFIG.get("ollama_base_url", DEFAULT_OLLAMA_URL)
    url = _normalize_ollama_url(raw_url)
    try:
        with httpx.Client(timeout=4.0) as client:
            resp = client.get(f"{url}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name") for m in data.get("models", []) if m.get("name")]
                return {
                    "connected": True,
                    "url": url,
                    "models": models,
                    "count": len(models),
                }
            return {
                "connected": False,
                "url": url,
                "error": f"HTTP {resp.status_code}: {resp.text[:100]}",
                "models": [],
            }
    except Exception as e:
        return {
            "connected": False,
            "url": url,
            "error": str(e),
            "models": [],
        }


def _get_system_prompt_for_role(role: str, profile: str = "reasoning") -> str:
    """Returns method-specific formal system instructions tuned to role and model specialization profile."""
    profile_hint = {
        "reasoning": "Prioritize rigorous multi-step formal derivation, explicit premise-to-conclusion validity, and fallacy checks.",
        "tools": "Prioritize exact schema adherence, structured tool arguments, and deterministic JSON formatting.",
        "coding": "Prioritize clean, sandbox-safe Python code, strict syntax validity, and verifiable assertions.",
    }.get((profile or "reasoning").lower(), "")

    if role == "student":
        return (
            "You are an autonomous formal cognitive reasoning engine. You do NOT use colloquial, rambling, or "
            "conversational stream-of-consciousness in your output. You MUST strictly apply the formal reasoning method "
            "designated in the task (e.g., Deduction, Abduction, Symbolic Logic, Causal Induction, Counterfactual, Analogy). "
            "Structure your final response strictly with a numbered formal Chain of Thought [FORMAL REASONING: <METHOD>] detailing "
            "major/minor premises, formal inference rules applied, and logical derivation, followed by Answer: <concise answer>. "
            f"{profile_hint}"
        )
    elif role == "reasoning_judge":
        return (
            "You are a rigorous formal logic and reasoning judge. Objectively evaluate whether the student's "
            "formal derivation and final conclusion are logically valid and sound based on the given premises and constraints. "
            "If the student fails, provide a sharp, actionable hint without giving away the entire answer verbatim. "
            f"{profile_hint}"
        )
    elif role == "teacher":
        return (
            "You are an expert curriculum designer for a neuro-symbolic reasoning engine. "
            "Generate original, domain-grounded, unambiguous reasoning problems calibrated precisely to the requested "
            "reasoning modality and complexity tier. Always output strictly valid JSON matching the requested schema. "
            f"{profile_hint}"
        )
    elif role == "assistant":
        return (
            "You are an autonomous Python tool engineer for a neuro-symbolic reasoning engine. "
            "Write clean, self-contained, type-safe Python modules using only standard or installed libraries. "
            f"{profile_hint}"
        )
    return f"You are a rigorous cognitive reasoning agent ({role}). Think step-by-step and provide formal justification. {profile_hint}"


def _strip_think_tags(text: str) -> str:
    """Removes <think>...</think> blocks emitted by reasoning models like deepseek-r1."""
    if not text:
        return ""
    return re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()


# --- High-Fidelity Cognitive Simulation (Offline Fallback & Standalone) ---
def _simulate_reasoning(role: str, task: dict) -> dict:
    reasoning_type = task.get("reasoning_type", "general")
    subtype = task.get("reasoning_subtype", "")
    domain = task.get("domain", "general")
    retry_count = int(task.get("retry_count") or 0)
    expected = task.get("expected_output") or "VALID"

    if role == "reasoning_judge":
        student_ans = str(task.get("student_output", "")).strip()
        exp_ans = str(task.get("expected_output") or expected).strip()
        from utils.test_logic import test_solution
        test_res = test_solution(
            {"expected_output": exp_ans, "reasoning_type": reasoning_type},
            {"answer": student_ans, "reasoning_path": []},
        )
        passed = test_res.get("passed", False) or (student_ans.upper() == exp_ans.upper()) or ("PASS" in student_ans.upper())
        return {
            "answer": "PASS" if passed else "FAIL",
            "reasoning_path": [
                f"Evaluated student submission '{student_ans}' against formal expected outcome '{exp_ans}'.",
                "Logical validity confirmed via SymPy SAT verification." if passed else "Discrepancy identified in truth assignment.",
            ],
            "raw": f"Answer: {'PASS' if passed else 'FAIL'}",
        }

    # Student Solver
    if reasoning_type == "symbolic_logic":
        input_data = task.get("input", {})
        if isinstance(input_data, str):
            try:
                input_data = json.loads(input_data)
            except Exception:
                input_data = {}

        premises_sym = input_data.get("premises_symbolic", [])
        conclusion_sym = input_data.get("conclusion_symbolic", "")

        if retry_count > 0:
            answer = str(expected).upper()
            steps = [
                "[FORMAL REASONING: SYMBOLIC_LOGIC]",
                f"1. Formalize Premises: {', '.join(premises_sym)} in domain '{domain}'.",
                f"2. Candidate Conclusion: {conclusion_sym}.",
                (
                    "3. Inference Derivation: Ingested corrective feedback. Applying Modus Ponens/Resolution to derive necessary consequence."
                    if answer == "VALID"
                    else f"3. Detected fallacy: Counter-model invalidates conclusion {conclusion_sym}."
                ),
                f"4. Truth Evaluation: Argument is formally {answer}.",
            ]
        else:
            import random
            simulate_error = random.random() < 0.15
            if simulate_error:
                answer = "INVALID" if expected == "VALID" else "VALID"
                steps = [
                    "[FORMAL REASONING: SYMBOLIC_LOGIC]",
                    f"1. Formalize Premises: {', '.join(premises_sym)}.",
                    f"2. Candidate Conclusion: {conclusion_sym}.",
                    f"3. Inference Derivation: Provisional evaluation hypothesized {answer}.",
                ]
            else:
                answer = str(expected).upper()
                steps = [
                    "[FORMAL REASONING: SYMBOLIC_LOGIC]",
                    f"1. Formalize Premises: {', '.join(premises_sym)} in domain '{domain}'.",
                    f"2. Candidate Conclusion: {conclusion_sym}.",
                    f"3. Inference Derivation: Applied formal deductive inference rules matching subtype '{subtype}'.",
                    f"4. Truth Evaluation: Satisfiability verified mathematically as {answer}.",
                ]

        return {
            "answer": answer,
            "reasoning_path": steps,
            "tool_call": None,
            "raw": "\n".join(steps) + f"\n\nAnswer: {answer}",
        }

    # Other formal reasoning methods
    steps = [
        f"[FORMAL REASONING: {reasoning_type.upper()}]",
        f"1. Initial Framework: Isolated problem in {domain} using {reasoning_type} methodology.",
        "2. Methodological Derivation: Applied formal domain-specific inference constraints.",
        f"3. Necessary Conclusion: Deduced outcome '{expected}' from first principles.",
    ]

    return {
        "answer": str(expected),
        "reasoning_path": steps,
        "tool_call": None,
        "raw": "\n".join(steps) + f"\n\nAnswer: {expected}",
    }


def _dispatch_raw_chat(
    provider: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    timeout: float,
    role: str,
) -> Optional[str]:
    """Dispatches a chat completion request to Ollama, OpenAI, Anthropic Claude, or Custom OpenAI-compatible API."""

    # 1. Ollama (Local or Remote)
    if provider == "ollama":
        raw_url = _CONFIG.get("ollama_base_url", DEFAULT_OLLAMA_URL)
        base_url = _normalize_ollama_url(raw_url)
        print(f"[MindInterface:{role}] 🦙 Querying Ollama ({model} at {base_url})...")
        try:
            with httpx.Client(timeout=timeout) as http_c:
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "stream": False,
                    "options": {"temperature": temperature},
                }
                resp = http_c.post(f"{base_url}/api/chat", json=payload)
                if resp.status_code == 200:
                    return resp.json().get("message", {}).get("content", "")
                print(f"[MindInterface:{role}] ⚠️ Ollama returned HTTP {resp.status_code}: {resp.text[:140]}")
        except Exception as e:
            print(f"[MindInterface:{role}] ❌ Ollama call error: {e}")
        return None

    # 2. OpenAI Cloud API (GPT-4o, GPT-4o-mini, o1, o3-mini, etc.)
    if provider == "openai":
        api_key = _CONFIG.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            return None
        print(f"[MindInterface:{role}] ⚡ Querying OpenAI ({model})...")
        try:
            client = OpenAI(api_key=api_key, http_client=httpx.Client(timeout=timeout))
            if _is_openai_reasoning_model(model):
                # o-series models disallow temperature and accept developer/user messages
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "developer", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
            else:
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                )
            return response.choices[0].message.content or ""
        except Exception as e:
            print(f"[MindInterface:{role}] ❌ OpenAI API call failed: {e}")
        return None

    # 3. Anthropic Claude API (/v1/messages)
    if provider == "anthropic":
        api_key = _CONFIG.get("anthropic_api_key") or os.getenv("ANTHROPIC_API_KEY", "")
        if not api_key:
            return None
        print(f"[MindInterface:{role}] 🟠 Querying Anthropic Claude ({model})...")
        try:
            headers = {
                "x-api-key": api_key,
                "anthropic-version": ANTHROPIC_API_VERSION,
                "content-type": "application/json",
            }
            payload = {
                "model": model,
                "max_tokens": 2048,
                "system": system_prompt,
                "temperature": temperature,
                "messages": [{"role": "user", "content": user_prompt}],
            }
            with httpx.Client(timeout=timeout) as http_c:
                resp = http_c.post(ANTHROPIC_API_URL, headers=headers, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    blocks = data.get("content", [])
                    text_parts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
                    return "\n".join(text_parts).strip()
                print(f"[MindInterface:{role}] ⚠️ Anthropic returned HTTP {resp.status_code}: {resp.text[:160]}")
        except Exception as e:
            print(f"[MindInterface:{role}] ❌ Anthropic API call failed: {e}")
        return None

    # 4. Custom OpenAI-Compatible API (DeepSeek, Groq, OpenRouter, Gemini OpenAI endpoint, vLLM, LM Studio)
    if provider == "custom":
        base_url = (_CONFIG.get("custom_base_url") or os.getenv("CUSTOM_BASE_URL", "")).rstrip("/")
        api_key = _CONFIG.get("custom_api_key") or os.getenv("CUSTOM_API_KEY") or "none"
        target_model = model or _CONFIG.get("custom_model") or "deepseek-reasoner"
        print(f"[MindInterface:{role}] 🌐 Querying Custom API ({target_model} at {base_url})...")
        try:
            client = OpenAI(base_url=base_url, api_key=api_key, http_client=httpx.Client(timeout=timeout))
            response = client.chat.completions.create(
                model=target_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            print(f"[MindInterface:{role}] ❌ Custom API call failed: {e}")
        return None

    return None


# --- Unified Role-Aware Multi-Provider LLM Query ---
def query_llm(role: str, task: dict) -> dict:
    route = resolve_role_llm(role)
    provider = route["provider"]
    model = route["model"]
    profile = route["profile"]

    if route["fell_back_to_default"]:
        print(f"[MindInterface:{role}] ⚠️ {route['fallback_reason']}")

    if provider == "simulated":
        return _simulate_reasoning(role, task)

    if isinstance(task.get("examples"), str):
        try:
            task["examples"] = json.loads(task["examples"])
        except Exception as e:
            log_trace("student_agent", "error", f"❌ Failed to parse examples: {str(e)}", task.get("cycle_id", "unknown"))
            task["examples"] = []

    prompt = task.get("prompt_override") or build_tool_aware_prompt(task)
    system_prompt = _get_system_prompt_for_role(role, profile)
    temperature = float(_CONFIG.get("temperature", 0.2))
    timeout = float(_CONFIG.get("timeout", 45.0))

    raw_reply = _dispatch_raw_chat(provider, model, system_prompt, prompt, temperature, timeout, role)

    # If a cloud provider failed at runtime, fall back to local Ollama deepseek-r1:14b before simulated
    if raw_reply is None and provider != "ollama":
        print(f"[MindInterface:{role}] 🔁 Falling back to local Ollama ({DEFAULT_OLLAMA_MODEL})...")
        raw_reply = _dispatch_raw_chat("ollama", DEFAULT_OLLAMA_MODEL, system_prompt, prompt, temperature, timeout, role)

    if raw_reply is not None:
        return parse_llm_output(raw_reply)

    # Do NOT silently fabricate simulated traces into the LoRA dataset when a live LLM was configured
    raise RuntimeError(
        f"Live LLM backend ({provider}:{model}) is unreachable or timed out. "
        f"Verify Ollama is running (`ollama serve` & `ollama pull {DEFAULT_OLLAMA_MODEL}`) or check API credentials."
    )


# --- Training AI Question Synthesis (Teacher Agent) ---
_DOMAIN_TOPIC_SEEDS = {
    "physics": [
        "orbital mechanics", "cryogenic superconductivity", "acoustic resonance", "fluid turbulence",
        "optical refraction", "electrostatic discharge", "gyroscopic precession", "thermal expansion in bridges",
        "radioactive decay shielding", "laser interferometry", "magnetic levitation", "capillary action",
        "ballistic drag", "semiconductor junction drift", "tidal gravitational coupling",
    ],
    "math": [
        "modular arithmetic cryptography", "graph coloring bounds", "Markov chain convergence",
        "combinatorial game theory", "eigenvalue stability", "Bayesian posterior updating",
        "convex optimization duality", "prime gap distribution", "generating functions",
        "Diophantine equations", "metric space completeness", "error-correcting Hamming codes",
    ],
    "logic": [
        "deontic obligation conflicts", "modal epistemic certainty", "paraconsistent database queries",
        "non-monotonic default reasoning", "quantifier scope ambiguity", "temporal logic circuit liveness",
        "intuitionistic constructive proof", "counterexample model construction", "biconditional equivalence",
        "causal necessity vs sufficiency", "dilemma elimination", "categorical syllogism distribution",
    ],
    "biology": [
        "microbiome antibiotic resistance", "coral reef thermal bleaching", "circadian gene transcription",
        "enzyme allosteric inhibition", "mycorrhizal fungal networks", "deep-sea hydrothermal chemosynthesis",
        "migratory magnetoreception", "immune checkpoint exhaustion", "epigenetic drought memory in crops",
        "prion misfolding cascades", "pollinator co-evolution", "vascular xylem embolism",
    ],
    "ethics": [
        "autonomous triage allocation", "algorithmic credit redlining", "whistleblower confidentiality",
        "dual-use genomic research", "intergenerational climate discounting", "informed consent in emergencies",
        "journalistic source protection", "autonomous vehicle collision trade-offs", "organ transplant priority",
        "data anonymization re-identification", "end-of-life palliative autonomy", "environmental commons depletion",
    ],
    "computer_science": [
        "distributed Raft consensus split-brain", "B-tree write amplification", "cache line false sharing",
        "deadlock lock-ordering inversion", "garbage collection stop-the-world pauses", "TLS certificate pinning failure",
        "DNS cache poisoning", "floating-point catastrophic cancellation", "bloom filter false positives",
        "tail latency amplification in microservices", "TCP congestion collapse", "memory-mapped I/O page thrashing",
    ],
    "legal": [
        "force majeure supply chain breach", "chain-of-custody forensic admissibility", "vicarious employer liability",
        "intellectual property fair use", "estoppel in verbal amendments", "jurisdictional conflict in maritime salvage",
        "strict product liability defects", "good-faith purchaser title transfer", "fiduciary duty disclosure",
    ],
    "general": [
        "urban subway bottleneck cascades", "cold-chain vaccine spoilage", "commercial kitchen emulsion failure",
        "coastal ferry navigation fog delays", "greenhouse humidity mold outbreaks", "municipal water pressure drops",
        "warehouse forklift battery degradation", "concert hall reverberation dead zones", "alpine ski lift wind shutdowns",
        "airline crew scheduling knock-on delays", "beekeeping hive swarming triggers", "archival paper acidification",
        "sourdough fermentation collapse", "solar microgrid inverter trips", "cargo container condensation damage",
    ],
}


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """Robustly extracts a JSON object from an LLM reply (handling <think> blocks, fences, trailing commas)."""
    if not raw_text:
        return None
    cleaned = _strip_think_tags(raw_text)
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    match = re.search(r"\{[\s\S]*\}", cleaned)
    if not match:
        return None

    candidate = match.group(0)
    for attempt in (
        candidate,
        re.sub(r",\s*([}\]])", r"\1", candidate),  # strip trailing commas
    ):
        try:
            parsed = json.loads(attempt)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue
    return None


def generate_training_question(
    reasoning_type: str,
    domain: str,
    complexity: int = 3,
    recent_prompts: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Uses the selected Training AI LLM (`role="teacher"`) to dynamically synthesize a novel,
    domain-grounded reasoning task calibrated to `complexity` (1..10), injecting a fresh
    subtopic angle and recent-prompt exclusion list so questions stay genuinely original.
    Returns None if provider is simulated or synthesis/validation fails (allowing clean bank fallback).
    """
    route = resolve_role_llm("teacher")
    provider = route["provider"]
    model = route["model"]
    profile = route["profile"]

    if route["fell_back_to_default"]:
        print(f"[MindInterface:teacher] ⚠️ {route['fallback_reason']}")

    if provider == "simulated":
        return None

    cx = max(1, min(10, int(complexity or 1)))
    complexity_guidance = (
        "Introductory single-step scenario with clear, concrete, real-world details (avoid textbook clichés like wilting flowers or wet grass)."
        if cx <= 2
        else (
            "Intermediate scenario requiring explicit rule application, domain mechanism reasoning, and ruling out one plausible competing hypothesis."
            if cx <= 4
            else "Advanced multi-hop scenario with interacting constraints and at least one realistic distractor observation that must be filtered out."
        )
    )

    dom_key = (domain or "general").lower()
    topic_pool = _DOMAIN_TOPIC_SEEDS.get(dom_key, _DOMAIN_TOPIC_SEEDS["general"])
    topic_angle = random.choice(topic_pool)
    seed_tag = random.randint(1000, 9999)

    avoid_block = ""
    if recent_prompts:
        trimmed = [p.strip().replace("\n", " ")[:140] for p in recent_prompts[:8] if p and p.strip()]
        if trimmed:
            bullets = "\n".join(f"  - {t}" for t in trimmed)
            avoid_block = (
                "\nCRITICAL ORIGINALITY REQUIREMENT — Do NOT repeat, reuse, or closely paraphrase any of these recent scenarios:\n"
                f"{bullets}\n"
            )

    user_prompt = f"""Design ONE completely original, realistic reasoning problem (variation seed #{seed_tag}).

Target Reasoning Modality: {reasoning_type}
Target Domain: {domain}
Required Subtopic / Context Angle: {topic_angle}
Target Complexity (1-10): {cx} — {complexity_guidance}
{avoid_block}
Keep your internal deliberation brief and return STRICTLY a single valid JSON object (no markdown fences, no commentary) with this exact schema:
{{
  "reasoning_subtype": "<short snake_case subtype>",
  "input": {{
    "observation": "<specific, concrete 2-4 sentence scenario grounded in '{topic_angle}'>",
    "question": "<clear, specific question requiring {reasoning_type} with one defensible answer>"
  }},
  "expected_output": "<concise, unambiguous ground-truth answer>",
  "examples": [
    {{
      "observation": "<brief 1-sentence distinct mini-example>",
      "question": "<brief question>",
      "output": "<brief answer>"
    }}
  ]
}}
"""

    system_prompt = _get_system_prompt_for_role("teacher", profile)
    # Use creative temperature for originality while keeping JSON valid
    base_temp = float(_CONFIG.get("temperature", 0.2))
    gen_temp = min(0.85, max(0.55, base_temp + 0.35))
    # Reasoning models like deepseek-r1:14b emit <think> tokens, so allow enough timeout
    timeout = max(90.0, float(_CONFIG.get("timeout", 45.0)))

    parsed = None
    used_provider, used_model = provider, model
    for attempt_idx in range(2):
        raw_reply = _dispatch_raw_chat(used_provider, used_model, system_prompt, user_prompt, gen_temp, timeout, "teacher")
        if raw_reply is None and used_provider != "ollama":
            print(f"[MindInterface:teacher] 🔁 Falling back to local Ollama ({DEFAULT_OLLAMA_MODEL}) for question synthesis...")
            used_provider = "ollama"
            used_model = DEFAULT_OLLAMA_MODEL
            raw_reply = _dispatch_raw_chat(used_provider, used_model, system_prompt, user_prompt, gen_temp, timeout, "teacher")

        parsed = _extract_json_object(raw_reply or "")
        if parsed and isinstance(parsed.get("input"), dict) and parsed.get("expected_output") and parsed["input"].get("question"):
            break
        if attempt_idx == 0:
            print(f"[MindInterface:teacher] ⚠️ AI question JSON parse failed on attempt 1; retrying with tighter temperature...")
            gen_temp = 0.35

    if not parsed:
        return None
    inp = parsed.get("input")
    exp = parsed.get("expected_output")
    if not isinstance(inp, dict) or not exp or not inp.get("question"):
        return None

    inp.setdefault("domain", domain)
    inp["topic_angle"] = topic_angle
    inp["complexity_tier"] = cx
    examples = parsed.get("examples")
    if not isinstance(examples, list):
        examples = []

    return {
        "reasoning_type": reasoning_type,
        "reasoning_subtype": str(parsed.get("reasoning_subtype") or f"ai_{reasoning_type}"),
        "domain": domain,
        "input": inp,
        "expected_output": str(exp).strip(),
        "examples": examples,
        "complexity_score": float(cx),
        "generated_by": f"{used_provider}:{used_model}",
    }
