# evolution/export_model.py
"""
Model Export & Packaging Pipeline for the Cognitive Reasoning Engine.

Automates:
1. Fixing & aligning the LoRA adapter path between `evolution/train_lora.py`
   and `evolution/Modelfile`.
2. Merging a trained PEFT LoRA adapter into the Hugging Face base model
   (`merge_and_unload()`).
3. Converting the merged Hugging Face model to GGUF (`convert_hf_to_gguf.py`)
   and quantizing (`llama-quantize`: Q4_K_M, Q5_K_M, Q6_K, Q8_0, F16).
4. Packaging a ready-to-push Hugging Face + Ollama bundle inside
   `evolution/exports/<export_name>/` containing:
   - `Modelfile` (aligned to standalone GGUF, local LoRA `ADAPTER`, or base recipe)
   - `README.md` (Hugging Face Model Card with YAML frontmatter + Ollama usage)
   - `export_manifest.json` (generation, profile, dataset & quantization provenance)
   - `push_to_hub.py` + `publish_commands.ps1` / `publish_commands.sh`
5. Optional execution of `ollama create`, `ollama push`, and Hugging Face Hub upload.

CLI Usage:
  python evolution/export_model.py --mode bundle --profile reasoning
  python evolution/export_model.py --mode full_gguf --profile reasoning --quant Q4_K_M --ollama-create
"""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import importlib.util
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import uuid
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv

_ENV_FILE = ROOT_DIR / ".env"
if _ENV_FILE.exists():
    try:
        load_dotenv(_ENV_FILE)
    except Exception:
        pass

from evolution.model_evolver import (
    EVOLUTION_DIR,
    MODELFILE_PATH,
    generate_lora_training_script,
    generate_ollama_modelfile,
    load_manifest,
    resolve_adapter_path,
)

EXPORTS_DIR = EVOLUTION_DIR / "exports"
CHECKPOINTS_DIR = EVOLUTION_DIR / "checkpoints"
LLAMA_CPP_LOCAL_DIR = EVOLUTION_DIR / "llama.cpp"
REQUIREMENTS_EVOLUTION_FILE = ROOT_DIR / "requirements-evolution.txt"
DEFAULT_HF_BASE = os.getenv("LORA_BASE_MODEL", "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B")
DEFAULT_OLLAMA_BASE = os.getenv("LLM_MODEL", "deepseek-r1:14b")

SUPPORTED_QUANTS = ["Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0", "F16"]
SUPPORTED_MODES = ["bundle", "merge_only", "full_gguf"]


@dataclass
class ExportConfig:
    export_mode: str = "bundle"  # "bundle" | "merge_only" | "full_gguf"
    profile: str = "reasoning"  # "reasoning" | "tools" | "coding"
    adapter_path: str = ""  # Empty => auto-resolve ./evolution/checkpoints/<profile>/final_adapter
    base_model_hf: str = DEFAULT_HF_BASE
    base_model_ollama: str = DEFAULT_OLLAMA_BASE
    export_name: str = ""  # Empty => auto-generated e.g. mind-reasoner-gen-665-reasoning
    ollama_tag: str = "mind-reasoner:latest"
    hf_repo_id: str = ""  # e.g. MindxCorp/mind-reasoner-14b-gguf
    quantization: str = "Q4_K_M"
    temperature: float = 0.2
    top_p: float = 0.95
    top_k: int = 40
    num_ctx: int = 8192
    license_id: str = "agpl-3.0"
    llama_cpp_dir: str = ""
    fix_modelfile_adapter: bool = True
    include_adapter: bool = True
    include_dataset: bool = False
    run_ollama_create: bool = False
    push_to_ollama: bool = False
    push_to_hf: bool = False
    hf_private: bool = False
    keep_f16_gguf: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _has_module(mod_name: str) -> bool:
    try:
        importlib.invalidate_caches()
        return importlib.util.find_spec(mod_name) is not None
    except Exception:
        return False


def _has_dist(dist_name: str) -> bool:
    """Checks installed pip package metadata (avoids local workspace folder shadowing like `datasets/`)."""
    try:
        importlib.invalidate_caches()
        importlib.metadata.version(dist_name)
        return True
    except importlib.metadata.PackageNotFoundError:
        return False
    except Exception:
        return False


def _sanitize_slug(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", (name or "").strip()).strip("-.")
    return cleaned or "mind-reasoner-export"


def discover_adapters() -> List[Dict[str, Any]]:
    """Scans `evolution/checkpoints/` for trained PEFT LoRA adapter directories."""
    found: List[Dict[str, Any]] = []
    if not CHECKPOINTS_DIR.exists():
        return found

    candidates: List[Tuple[str, Path]] = []
    for sub in sorted(CHECKPOINTS_DIR.iterdir()):
        if not sub.is_dir():
            continue
        final_dir = sub / "final_adapter"
        if final_dir.is_dir() and (final_dir / "adapter_config.json").exists():
            candidates.append((sub.name, final_dir))
        elif (sub / "adapter_config.json").exists():
            candidates.append((sub.name, sub))

        # Also detect periodic step checkpoints (e.g. checkpoint-200, checkpoint-400)
        step_ckpts = sorted(
            [p for p in sub.iterdir() if p.is_dir() and p.name.startswith("checkpoint-") and (p / "adapter_config.json").exists()],
            key=lambda p: int(re.sub(r"[^0-9]", "", p.name) or "0"),
            reverse=True,
        )
        for ckpt in step_ckpts[:3]:
            candidates.append((f"{sub.name}/{ckpt.name}", ckpt))

    # Also check legacy flat path `evolution/checkpoints/final_adapter`
    legacy = CHECKPOINTS_DIR / "final_adapter"
    if legacy.is_dir() and not any(p == legacy for _, p in candidates):
        candidates.append(("default", legacy))

    for profile_name, path in candidates:
        cfg_file = path / "adapter_config.json"
        weights_file = path / "adapter_model.safetensors"
        alt_weights = path / "adapter_model.bin"
        has_weights = weights_file.exists() or alt_weights.exists()
        size_mb = 0.0
        for f in path.rglob("*"):
            if f.is_file():
                size_mb += f.stat().st_size / (1024 * 1024)
        base_model_hint = ""
        if cfg_file.exists():
            try:
                cfg_data = json.loads(cfg_file.read_text(encoding="utf-8"))
                base_model_hint = str(cfg_data.get("base_model_name_or_path") or "")
            except Exception:
                pass
        try:
            rel_path = "./" + path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
        except Exception:
            rel_path = str(path)

        found.append({
            "profile": profile_name,
            "path": rel_path,
            "abs_path": str(path.resolve()),
            "has_config": cfg_file.exists(),
            "has_weights": has_weights,
            "size_mb": round(size_mb, 2),
            "base_model": base_model_hint,
        })
    return found


def find_llama_cpp_tools(llama_cpp_dir: str = "") -> Dict[str, Optional[str]]:
    """Locates `convert_hf_to_gguf.py` and `llama-quantize` binary."""
    search_roots: List[Path] = []
    if llama_cpp_dir:
        search_roots.append(Path(llama_cpp_dir))
    env_dir = os.getenv("LLAMA_CPP_DIR", "").strip()
    if env_dir:
        search_roots.append(Path(env_dir))
    search_roots.extend([
        LLAMA_CPP_LOCAL_DIR,
        ROOT_DIR / "llama.cpp",
        ROOT_DIR.parent / "llama.cpp",
        Path.home() / "llama.cpp",
    ])

    convert_script: Optional[str] = None
    quantize_bin: Optional[str] = None

    for root in search_roots:
        if not root.exists():
            continue
        if not convert_script:
            for fname in ("convert_hf_to_gguf.py", "convert-hf-to-gguf.py"):
                cand = root / fname
                if cand.exists():
                    convert_script = str(cand.resolve())
                    break
        if not quantize_bin:
            for q_rel in (
                "llama-quantize.exe",
                "llama-quantize",
                "build/bin/Release/llama-quantize.exe",
                "build/bin/llama-quantize.exe",
                "build/bin/llama-quantize",
                "quantize.exe",
                "quantize",
            ):
                qcand = root / q_rel
                if qcand.exists():
                    quantize_bin = str(qcand.resolve())
                    break
            # Fallback recursive search inside downloaded release folder
            if not quantize_bin and root == LLAMA_CPP_LOCAL_DIR:
                for qcand in root.rglob("llama-quantize*"):
                    if qcand.is_file() and (qcand.suffix in ("", ".exe")):
                        quantize_bin = str(qcand.resolve())
                        break
        if convert_script and quantize_bin:
            break

    if not convert_script:
        convert_script = shutil.which("convert_hf_to_gguf.py") or shutil.which("convert-hf-to-gguf.py")
    if not quantize_bin:
        quantize_bin = shutil.which("llama-quantize") or shutil.which("quantize")

    return {
        "convert_hf_to_gguf": convert_script,
        "llama_quantize": quantize_bin,
    }


def list_existing_exports() -> List[Dict[str, Any]]:
    """Lists previously created export bundles under `evolution/exports/`."""
    items: List[Dict[str, Any]] = []
    if not EXPORTS_DIR.exists():
        return items

    for d in sorted(EXPORTS_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not d.is_dir():
            continue
        manifest_path = d / "export_manifest.json"
        meta: Dict[str, Any] = {}
        if manifest_path.exists():
            try:
                meta = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        ggufs = [p.name for p in d.glob("*.gguf")]
        items.append({
            "name": d.name,
            "path": "./" + d.resolve().relative_to(ROOT_DIR.resolve()).as_posix(),
            "abs_path": str(d.resolve()),
            "mode": meta.get("export_mode", "bundle"),
            "generation": meta.get("generation", "unknown"),
            "quantization": meta.get("quantization", ""),
            "created_at": meta.get("created_at", ""),
            "gguf_files": ggufs,
            "has_modelfile": (d / "Modelfile").exists(),
            "has_readme": (d / "README.md").exists(),
            "has_adapter": (d / "adapter").is_dir(),
        })
    return items[:15]


def _mask_secret(val: str) -> str:
    if not val:
        return ""
    if len(val) > 12:
        return f"{val[:6]}...{val[-4:]}"
    return "***"


def resolve_hf_token(override_token: str = "") -> Tuple[str, str]:
    """
    Resolves a Hugging Face token in priority order:
    1. Explicit inline override token
    2. `HF_API_TOKEN` in environment / `.env`
    3. `HF_TOKEN` in environment / `.env`
    4. Cached Hugging Face CLI login token (`~/.cache/huggingface/token`)
    Returns `(token, source)`.
    """
    if override_token and override_token.strip():
        return override_token.strip(), "inline_input"

    env_api = (os.getenv("HF_API_TOKEN") or "").strip()
    if env_api:
        return env_api, "env:HF_API_TOKEN"

    env_tok = (os.getenv("HF_TOKEN") or "").strip()
    if env_tok:
        return env_tok, "env:HF_TOKEN"

    hf_home = Path(os.getenv("HF_HOME", str(Path.home() / ".cache" / "huggingface")))
    token_file = hf_home / "token"
    if token_file.exists():
        try:
            cached = token_file.read_text(encoding="utf-8").strip()
            if cached:
                return cached, "hf_cli_cache"
        except Exception:
            pass

    return "", "missing"


def save_hf_token_to_env(token: str) -> Dict[str, Any]:
    """Saves `HF_API_TOKEN` cleanly to `.env` and updates the live process environment."""
    cleaned = (token or "").strip()
    if not cleaned:
        raise ValueError("Hugging Face token cannot be empty.")

    from llm.mind_interface import persist_env_updates

    os.environ["HF_API_TOKEN"] = cleaned
    persisted = persist_env_updates({"HF_API_TOKEN": cleaned})
    return {
        "status": "saved",
        "persisted_to_env": persisted,
        "has_hf_token": True,
        "hf_token_masked": _mask_secret(cleaned),
        "hf_token_source": "env:HF_API_TOKEN",
    }


def inspect_ollama_auth() -> Dict[str, Any]:
    """Checks local Ollama CLI and Ed25519 keypair used by `ollama push`."""
    ollama_bin = shutil.which("ollama")
    ollama_dir = Path.home() / ".ollama"
    priv_key = ollama_dir / "id_ed25519"
    pub_key = ollama_dir / "id_ed25519.pub"
    pub_preview = ""
    if pub_key.exists():
        try:
            raw_pub = pub_key.read_text(encoding="utf-8").strip()
            pub_preview = raw_pub[:44] + ("..." if len(raw_pub) > 44 else "")
        except Exception:
            pass
    return {
        "ollama_cli": bool(ollama_bin),
        "ollama_path": ollama_bin,
        "keypair_exists": priv_key.exists() and pub_key.exists(),
        "priv_key_exists": priv_key.exists(),
        "pub_key_exists": pub_key.exists(),
        "pub_key_path": str(pub_key),
        "pub_key_preview": pub_preview,
    }


def validate_ollama_tag_for_push(tag: str) -> Tuple[bool, str]:
    """`ollama push` requires a namespaced tag: `<ollama-username>/<model>[:tag]`."""
    t = (tag or "").strip()
    if not t:
        return False, "Target Ollama Model Tag is empty."
    if " " in t:
        return False, "Ollama tag cannot contain spaces."
    if "/" not in t:
        return False, f"Tag '{t}' has no namespace. `ollama push` requires '<ollama-username>/<model>:<tag>' (e.g. 'mindxcorp/mind-reasoner:latest')."
    ns, rest = t.split("/", 1)
    if not ns or not rest or rest.startswith(":"):
        return False, f"Invalid namespaced Ollama tag '{t}'."
    return True, f"Valid namespaced Ollama tag '{t}'."


def validate_hf_repo_id(repo_id: str) -> Tuple[bool, str]:
    """Validates Hugging Face repo ID format (`namespace/repo-name`)."""
    r = (repo_id or "").strip()
    if not r:
        return False, "Target Hugging Face Repo ID is required (e.g. 'MindxCorp/mind-reasoner-14b-gguf')."
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$", r):
        return False, f"Invalid Hugging Face Repo ID '{r}'. Expected 'username-or-org/repo-name'."
    return True, f"Valid Hugging Face Repo ID '{r}'."


def verify_publish_credentials(
    check_hf: bool = False,
    check_ollama: bool = False,
    hf_repo_id: str = "",
    ollama_tag: str = "",
    hf_token_override: str = "",
) -> Dict[str, Any]:
    """
    Runs live pre-flight credential & target validation ONLY for the selected
    publishing targets (`check_hf` and/or `check_ollama`).
    """
    result: Dict[str, Any] = {
        "ok": True,
        "hf": None,
        "ollama": None,
    }

    if check_hf:
        hf_checks: List[Dict[str, str]] = []
        hf_ok = True
        has_hub = _has_module("huggingface_hub")
        if has_hub:
            hf_checks.append({"level": "ok", "message": "`huggingface_hub` package is installed."})
        else:
            hf_ok = False
            hf_checks.append({"level": "error", "message": "`huggingface_hub` is not installed (`pip install huggingface_hub`)."})

        repo_ok, repo_msg = validate_hf_repo_id(hf_repo_id)
        hf_checks.append({"level": "ok" if repo_ok else "error", "message": repo_msg})
        if not repo_ok:
            hf_ok = False

        token, source = resolve_hf_token(hf_token_override)
        user_info: Dict[str, Any] = {}
        if not token:
            hf_ok = False
            hf_checks.append({
                "level": "error",
                "message": "No Hugging Face token found. Add a Write token to `HF_API_TOKEN` in `.env` (or paste it above and click Save).",
            })
        else:
            hf_checks.append({
                "level": "ok",
                "message": f"Token loaded from {source} ({_mask_secret(token)}).",
            })
            if has_hub:
                try:
                    from huggingface_hub import HfApi  # type: ignore

                    api = HfApi(token=token)
                    who = api.whoami()
                    username = who.get("name") or who.get("fullname") or "authenticated-user"
                    orgs = [o.get("name") for o in (who.get("orgs") or []) if isinstance(o, dict) and o.get("name")]
                    auth_meta = who.get("auth") or {}
                    access_token = auth_meta.get("accessToken") or {}
                    role = str(access_token.get("role") or "").lower()
                    user_info = {"username": username, "orgs": orgs, "role": role or "unknown"}

                    if role == "read":
                        hf_ok = False
                        hf_checks.append({
                            "level": "error",
                            "message": f"Authenticated as @{username}, but token role is READ-ONLY. A Write or fine-grained repo-write token is required to create/upload models.",
                        })
                    else:
                        role_note = f" (role: {role})" if role else ""
                        org_note = f" | orgs: {', '.join(orgs)}" if orgs else ""
                        hf_checks.append({
                            "level": "ok",
                            "message": f"Authenticated to Hugging Face Hub as @{username}{role_note}{org_note}.",
                        })
                except Exception as e:
                    hf_ok = False
                    hf_checks.append({
                        "level": "error",
                        "message": f"Hugging Face token verification failed: {str(e)[:220]}",
                    })

        result["hf"] = {
            "ok": hf_ok,
            "has_token": bool(token),
            "token_masked": _mask_secret(token),
            "token_source": source,
            "user": user_info,
            "checks": hf_checks,
        }
        if not hf_ok:
            result["ok"] = False

    if check_ollama:
        ol_checks: List[Dict[str, str]] = []
        ol_ok = True
        ol_auth = inspect_ollama_auth()

        if ol_auth["ollama_cli"]:
            ver_text = ""
            try:
                proc = subprocess.run([ol_auth["ollama_path"], "--version"], capture_output=True, text=True, timeout=5)
                ver_text = (proc.stdout or proc.stderr or "").strip()
            except Exception:
                pass
            ol_checks.append({
                "level": "ok",
                "message": f"Ollama CLI found ({ver_text or ol_auth['ollama_path']}).",
            })
        else:
            ol_ok = False
            ol_checks.append({"level": "error", "message": "Ollama CLI not found on PATH."})

        if ol_auth["keypair_exists"]:
            ol_checks.append({
                "level": "ok",
                "message": f"Local Ollama Ed25519 keypair found ({ol_auth['pub_key_preview']}). Ensure this public key is added at ollama.com/settings/keys (or run `ollama signin`).",
            })
        else:
            ol_ok = False
            ol_checks.append({
                "level": "error",
                "message": f"Local Ollama keypair not found at {ol_auth['pub_key_path']}. Start Ollama once or run `ollama signin` to generate and link your key.",
            })

        tag_ok, tag_msg = validate_ollama_tag_for_push(ollama_tag)
        ol_checks.append({"level": "ok" if tag_ok else "error", "message": tag_msg})
        if not tag_ok:
            ol_ok = False

        result["ollama"] = {
            "ok": ol_ok,
            "auth": ol_auth,
            "checks": ol_checks,
        }
        if not ol_ok:
            result["ok"] = False

    return result


def inspect_export_environment() -> Dict[str, Any]:
    """Returns full readiness telemetry for the Mission Control Export popup."""
    manifest = load_manifest()
    gen_name = manifest.get("current_generation", "Mind-Gen-0")
    gen_num = int(manifest.get("generation_number", 0))
    adapters = discover_adapters()
    llama_tools = find_llama_cpp_tools()

    # Count CoT training samples if exported
    cot_file = ROOT_DIR / "datasets" / "fine_tune_cot.jsonl"
    cot_count = 0
    if cot_file.exists():
        try:
            with open(cot_file, "r", encoding="utf-8") as f:
                cot_count = sum(1 for line in f if line.strip())
        except Exception:
            pass

    has_torch = _has_dist("torch") or _has_module("torch")
    has_transformers = _has_dist("transformers") or _has_module("transformers")
    has_peft = _has_dist("peft") or _has_module("peft")
    has_trl = _has_dist("trl") or _has_module("trl")
    has_accelerate = _has_dist("accelerate") or _has_module("accelerate")
    has_bitsandbytes = _has_dist("bitsandbytes") or _has_module("bitsandbytes")
    has_datasets = _has_dist("datasets")
    has_gguf = _has_dist("gguf") or _has_module("gguf")
    has_hf_hub = _has_dist("huggingface-hub") or _has_module("huggingface_hub")
    ollama_auth = inspect_ollama_auth()

    cuda_available = False
    gpu_name = ""
    torch_version = ""
    if has_torch:
        try:
            torch_version = importlib.metadata.version("torch")
        except Exception:
            pass
        try:
            import torch  # type: ignore

            cuda_available = bool(torch.cuda.is_available())
            if cuda_available:
                gpu_name = torch.cuda.get_device_name(0)
        except Exception:
            pass

    ml_stack_ready = bool(has_torch and has_transformers and has_peft and has_accelerate)
    training_stack_ready = bool(ml_stack_ready and has_trl and has_datasets)
    gguf_tools_ready = bool(llama_tools["convert_hf_to_gguf"] and llama_tools["llama_quantize"])

    hf_token, hf_token_source = resolve_hf_token()
    has_hf_token = bool(hf_token)
    active_profile = os.getenv("LORA_PROFILE", os.getenv("TRAINING_LLM_PROFILE", "reasoning")).lower()
    suggested_name = _sanitize_slug(f"mind-reasoner-gen-{gen_num}-{active_profile}")

    return {
        "generation": gen_name,
        "generation_number": gen_num,
        "active_profile": active_profile,
        "cot_dataset_samples": cot_count,
        "adapters": adapters,
        "has_trained_adapter": any(a["has_weights"] for a in adapters),
        "tools": {
            "torch": has_torch,
            "torch_version": torch_version,
            "transformers": has_transformers,
            "peft": has_peft,
            "trl": has_trl,
            "accelerate": has_accelerate,
            "bitsandbytes": has_bitsandbytes,
            "datasets": has_datasets,
            "gguf": has_gguf,
            "huggingface_hub": has_hf_hub,
            "ml_stack_ready": ml_stack_ready,
            "training_stack_ready": training_stack_ready,
            "gguf_tools_ready": gguf_tools_ready,
            "requirements_evolution_exists": REQUIREMENTS_EVOLUTION_FILE.exists(),
            "llama_cpp_local_dir": str(LLAMA_CPP_LOCAL_DIR),
            "cuda_available": cuda_available,
            "gpu_name": gpu_name,
            "ollama_cli": ollama_auth["ollama_cli"],
            "ollama_path": ollama_auth["ollama_path"],
            "ollama_key_exists": ollama_auth["keypair_exists"],
            "ollama_pub_key_path": ollama_auth["pub_key_path"],
            "ollama_pub_key_preview": ollama_auth["pub_key_preview"],
            "convert_hf_to_gguf": llama_tools["convert_hf_to_gguf"],
            "llama_quantize": llama_tools["llama_quantize"],
            "has_hf_token": has_hf_token,
            "hf_token_masked": _mask_secret(hf_token),
            "hf_token_source": hf_token_source,
        },
        "defaults": {
            "export_name": suggested_name,
            "base_model_hf": os.getenv("LORA_BASE_MODEL", "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B"),
            "base_model_ollama": os.getenv("LLM_MODEL", "deepseek-r1:14b"),
            "ollama_tag": "mind-reasoner:latest",
            "quantization": "Q4_K_M",
            "temperature": float(os.getenv("LLM_TEMPERATURE", "0.2")),
            "num_ctx": 8192,
            "profile": active_profile,
            "adapter_path": (
                adapters[0]["path"]
                if adapters
                else f"./evolution/checkpoints/{active_profile}/final_adapter"
            ),
        },
        "supported_quants": SUPPORTED_QUANTS,
        "existing_exports": list_existing_exports(),
    }


def _build_bundle_modelfile(
    generation_name: str,
    cfg: ExportConfig,
    gguf_filename: Optional[str] = None,
    bundled_adapter_rel: Optional[str] = None,
) -> str:
    """Builds a standalone Ollama Modelfile tailored to GGUF, local LoRA adapter, or base model."""
    if gguf_filename:
        from_line = f"FROM ./{gguf_filename}"
        adapter_section = "# Standalone merged & quantized GGUF weights — no separate adapter required."
    else:
        from_line = f"FROM {cfg.base_model_ollama}"
        if bundled_adapter_rel:
            adapter_section = f"# Trained LoRA adapter ({cfg.profile} profile):\nADAPTER {bundled_adapter_rel}"
        else:
            canonical = f"./evolution/checkpoints/{cfg.profile}/final_adapter"
            adapter_section = (
                f"# No trained LoRA checkpoint found during bundle export.\n"
                f"# Run `python evolution/train_lora.py` and attach:\n"
                f"# ADAPTER {canonical}"
            )

    return f"""# Ollama Modelfile — Exported by Cognitive Reasoning Engine
# Generation: {generation_name}
# Profile: {cfg.profile}
# Export Mode: {cfg.export_mode}
{from_line}

{adapter_section}

PARAMETER temperature {cfg.temperature}
PARAMETER top_p {cfg.top_p}
PARAMETER top_k {cfg.top_k}
PARAMETER num_ctx {cfg.num_ctx}

SYSTEM \"\"\"You are Mind-Reasoner ({generation_name}), a neuro-symbolic formal reasoning model evolved by the Cognitive Reasoning Engine.
You methodically solve complex inquiries across formal reasoning modalities:
1. SYMBOLIC LOGIC (Copi): Translate premises to propositional/predicate notation (~, •, ∨, ⊃, ≡, (x), (∃x)), apply Copi's 19 Rules of Inference & Replacement, test truth-table critical rows, and detect formal fallacies.
2. DEDUCTION: Major premise (universal law), minor premise (instantiation), formal derivation, necessary conclusion.
3. ABDUCTION: Observation, background constraints, competing hypotheses, Occam's razor parsimony selection.
4. CAUSAL INDUCTION: Empirical observations, Mill's Methods (Agreement/Difference), invariant causal mechanism.
5. COUNTERFACTUAL: Factual base, causal graph, Pearl do-calculus intervention, alternate trajectory.
6. ANALOGICAL: Base relation, target structure, relational isomorphism, projected inference.
7. CONTRASTIVE: Fact vs. Foil, shared baseline, differentiating causal delta.
8. TELEOLOGICAL & TELEO-ABDUCTION: System telos, environmental constraints, adaptive means-end selection.
9. FUZZY & PHILOSOPHICAL DEDUCTION: Confidence aggregation, foundational axioms, dialectical non-contradiction.

Always present your step-by-step logical derivation under [FORMAL REASONING: <TYPE>] and conclude strictly with:
Answer: <VALID / INVALID or final verified answer>
\"\"\"
"""


def _build_hf_model_card(
    generation_name: str,
    gen_num: int,
    cfg: ExportConfig,
    gguf_filename: Optional[str],
    has_adapter: bool,
    has_merged: bool,
    cot_samples: int,
) -> str:
    """Generates a Hugging Face Hub-compatible README.md Model Card with YAML frontmatter."""
    hf_repo = cfg.hf_repo_id or f"<your-hf-username>/{cfg.export_name}"
    tags = [
        "cognitive-reasoning-engine",
        "neuro-symbolic",
        "formal-logic",
        "copi-symbolic-logic",
        "chain-of-thought",
        "ollama",
        cfg.profile,
    ]
    if gguf_filename:
        tags.append("gguf")
    if has_adapter:
        tags.append("lora")
        tags.append("peft")

    tags_yaml = "\n".join(f"  - {t}" for t in tags)

    artifact_lines = []
    if gguf_filename:
        artifact_lines.append(f"- **Standalone GGUF (`{cfg.quantization}`):** `{gguf_filename}`")
    if has_merged:
        artifact_lines.append("- **Merged Hugging Face Weights:** `merged_hf/`")
    if has_adapter:
        artifact_lines.append("- **PEFT LoRA Adapter:** `adapter/`")
    artifact_lines.append("- **Ollama Modelfile:** `Modelfile`")

    ollama_pull_snippet = (
        f"```bash\n# Run directly from Hugging Face in Ollama:\nollama run hf.co/{hf_repo}:{cfg.quantization}\n```"
        if gguf_filename
        else f"```bash\n# Create locally in Ollama from this bundle:\nollama create {cfg.ollama_tag} -f Modelfile\nollama run {cfg.ollama_tag}\n```"
    )

    return f"""---
base_model: {cfg.base_model_hf}
license: {cfg.license_id}
pipeline_tag: text-generation
tags:
{tags_yaml}
---

# {cfg.export_name}

Evolved by the **[Cognitive Reasoning Engine](https://github.com/MindxCorp/reasoning-engine)** — Generation **`{generation_name}`** (`profile: {cfg.profile}`).

## Model Details

| Field | Value |
| :--- | :--- |
| **Generation** | `{generation_name}` (#{gen_num}) |
| **Base Model (HF)** | `{cfg.base_model_hf}` |
| **Base Model (Ollama)** | `{cfg.base_model_ollama}` |
| **Specialization Profile** | `{cfg.profile}` |
| **Export Mode** | `{cfg.export_mode}` |
| **Quantization** | `{cfg.quantization if gguf_filename else "N/A (Recipe / Adapter Bundle)"}` |
| **Distilled CoT Traces** | `{cot_samples}` |
| **Exported At (UTC)** | `{datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")}` |

## Included Artifacts

{chr(10).join(artifact_lines)}

## Quick Start with Ollama

{ollama_pull_snippet}

### Create & Push to Ollama Registry
```bash
ollama create {cfg.ollama_tag} -f Modelfile
ollama push {cfg.ollama_tag}
```
"""


def _build_push_scripts(bundle_dir: Path, cfg: ExportConfig) -> Dict[str, str]:
    """Generates standalone Python, PowerShell, and Bash publish scripts inside the bundle."""
    hf_repo = cfg.hf_repo_id or f"MindxCorp/{cfg.export_name}"

    push_py = f'''#!/usr/bin/env python3
"""Upload this exported model bundle to Hugging Face Hub."""
import os
from pathlib import Path
from huggingface_hub import HfApi

REPO_ID = os.getenv("HF_REPO_ID", "{hf_repo}")
TOKEN = os.getenv("HF_API_TOKEN") or os.getenv("HF_TOKEN")
PRIVATE = {str(bool(cfg.hf_private))}
BUNDLE_DIR = Path(__file__).resolve().parent

def main():
    api = HfApi(token=TOKEN)
    api.create_repo(repo_id=REPO_ID, repo_type="model", private=PRIVATE, exist_ok=True)
    print(f"Uploading {{BUNDLE_DIR}} -> https://huggingface.co/{{REPO_ID}} ...")
    api.upload_folder(
        folder_path=str(BUNDLE_DIR),
        repo_id=REPO_ID,
        repo_type="model",
        ignore_patterns=["merged_hf/*.tmp", "__pycache__/*"],
    )
    print(f"Done! Model available at: https://huggingface.co/{{REPO_ID}}")

if __name__ == "__main__":
    main()
'''
    (bundle_dir / "push_to_hub.py").write_text(push_py, encoding="utf-8")

    ps1 = f"""# Publish commands for {cfg.export_name}
Set-Location "{bundle_dir.resolve()}"

# 1. Build local Ollama model
ollama create {cfg.ollama_tag} -f Modelfile

# 2. Optional: Push standalone model to Ollama Registry (requires `ollama signin` & namespace tag e.g. user/model)
# ollama push {cfg.ollama_tag}

# 3. Upload bundle to Hugging Face Hub (requires `pip install huggingface_hub` & HF_TOKEN / HF_API_TOKEN)
python push_to_hub.py
"""
    (bundle_dir / "publish_commands.ps1").write_text(ps1, encoding="utf-8")

    sh = f"""#!/usr/bin/env bash
set -euo pipefail
cd "{bundle_dir.resolve().as_posix()}"

# 1. Build local Ollama model
ollama create {cfg.ollama_tag} -f Modelfile

# 2. Optional: Push standalone model to Ollama Registry
# ollama push {cfg.ollama_tag}

# 3. Upload bundle to Hugging Face Hub
python3 push_to_hub.py
"""
    (bundle_dir / "publish_commands.sh").write_text(sh, encoding="utf-8")

    return {
        "ollama_create": f'ollama create {cfg.ollama_tag} -f "{(bundle_dir / "Modelfile").resolve()}"',
        "ollama_push": f"ollama push {cfg.ollama_tag}",
        "hf_upload": f'python "{(bundle_dir / "push_to_hub.py").resolve()}"',
        "ollama_run_hf": f"ollama run hf.co/{hf_repo}:{cfg.quantization}",
    }


def _merge_lora_to_hf(
    base_model_hf: str,
    adapter_dir: Path,
    merged_out_dir: Path,
    log: Callable[[str, int, str], None],
) -> Path:
    """Merges a trained PEFT LoRA adapter into the base Hugging Face model (`merge_and_unload`)."""
    if not (_has_module("torch") and _has_module("transformers") and _has_module("peft")):
        raise RuntimeError(
            "Merging LoRA weights requires `torch`, `transformers`, and `peft`. "
            "Install them (`pip install torch transformers peft accelerate`) or use `bundle` mode."
        )
    if not (adapter_dir / "adapter_config.json").exists():
        raise FileNotFoundError(
            f"No trained LoRA adapter found at '{adapter_dir}'. "
            "Run `python evolution/train_lora.py` first to train the adapter, or choose `bundle` mode."
        )

    import inspect
    import torch  # type: ignore
    from transformers import AutoModelForCausalLM, AutoTokenizer, PreTrainedModel  # type: ignore
    from peft import PeftModel  # type: ignore

    log("merge", 25, f"Loading base model '{base_model_hf}' for LoRA merge...")
    dtype = torch.bfloat16 if (torch.cuda.is_available() and torch.cuda.is_bf16_supported()) else torch.float16
    load_kwargs: Dict[str, Any] = {
        "device_map": "auto" if torch.cuda.is_available() else "cpu",
        "low_cpu_mem_usage": True,
    }
    pt_params = inspect.signature(PreTrainedModel.from_pretrained).parameters
    if "dtype" in pt_params:
        load_kwargs["dtype"] = dtype
    else:
        load_kwargs["torch_dtype"] = dtype
    if hasattr(PreTrainedModel, "set_use_kernels") and not _has_module("triton"):
        load_kwargs["use_kernels"] = False

    base_model = AutoModelForCausalLM.from_pretrained(base_model_hf, **load_kwargs)
    tokenizer = AutoTokenizer.from_pretrained(str(adapter_dir) if (adapter_dir / "tokenizer_config.json").exists() else base_model_hf)

    log("merge", 40, f"Attaching PEFT LoRA adapter from '{adapter_dir}' and calling merge_and_unload()...")
    peft_model = PeftModel.from_pretrained(base_model, str(adapter_dir))
    merged = peft_model.merge_and_unload()

    merged_out_dir.mkdir(parents=True, exist_ok=True)
    log("merge", 55, f"Saving merged safetensors weights & tokenizer to '{merged_out_dir}'...")
    merged.save_pretrained(str(merged_out_dir), safe_serialization=True)
    tokenizer.save_pretrained(str(merged_out_dir))
    return merged_out_dir


def _convert_and_quantize_gguf(
    merged_dir: Path,
    bundle_dir: Path,
    export_name: str,
    quantization: str,
    llama_cpp_dir: str,
    keep_f16_gguf: bool,
    log: Callable[[str, int, str], None],
) -> Path:
    """Converts merged Hugging Face weights to F16 GGUF and quantizes with `llama-quantize`."""
    tools = find_llama_cpp_tools(llama_cpp_dir)
    convert_script = tools.get("convert_hf_to_gguf")
    quantize_bin = tools.get("llama_quantize")

    if not convert_script:
        raise FileNotFoundError(
            "Could not find `convert_hf_to_gguf.py` from llama.cpp. "
            "Clone https://github.com/ggml-org/llama.cpp and set `llama_cpp_dir` (or env `LLAMA_CPP_DIR`)."
        )

    f16_path = bundle_dir / f"{export_name}-F16.gguf"
    log("gguf_convert", 65, f"Converting merged model to F16 GGUF via {Path(convert_script).name}...")
    cmd_convert = [
        sys.executable,
        convert_script,
        str(merged_dir),
        "--outfile",
        str(f16_path),
        "--outtype",
        "f16",
    ]
    proc = subprocess.run(cmd_convert, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"GGUF conversion failed (exit {proc.returncode}): {(proc.stderr or proc.stdout)[-600:]}")

    quant = quantization.upper()
    if quant == "F16":
        log("gguf_quantize", 82, f"Keeping F16 GGUF at {f16_path.name}.")
        return f16_path

    if not quantize_bin:
        raise FileNotFoundError(
            f"F16 GGUF created at '{f16_path}', but `llama-quantize` binary was not found to quantize to {quant}. "
            "Build llama.cpp or choose quantization = F16."
        )

    quant_path = bundle_dir / f"{export_name}-{quant}.gguf"
    log("gguf_quantize", 78, f"Quantizing {f16_path.name} -> {quant_path.name} ({quant})...")
    cmd_quant = [quantize_bin, str(f16_path), str(quant_path), quant]
    proc_q = subprocess.run(cmd_quant, capture_output=True, text=True)
    if proc_q.returncode != 0:
        raise RuntimeError(f"llama-quantize failed (exit {proc_q.returncode}): {(proc_q.stderr or proc_q.stdout)[-600:]}")

    if not keep_f16_gguf and f16_path.exists():
        try:
            f16_path.unlink()
            log("gguf_quantize", 84, f"Removed intermediate F16 GGUF ({f16_path.name}) to save disk space.")
        except Exception:
            pass

    return quant_path


def run_export(
    cfg: ExportConfig,
    on_progress: Optional[Callable[[str, int, str], None]] = None,
) -> Dict[str, Any]:
    """Executes the configured model export workflow and returns a structured result summary."""
    logs: List[str] = []

    def _log(stage: str, pct: int, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{stage.upper()}] {msg}"
        logs.append(line)
        if on_progress:
            on_progress(stage, pct, line)

    manifest = load_manifest()
    gen_name = manifest.get("current_generation", "Mind-Gen-0")
    gen_num = int(manifest.get("generation_number", 0))

    mode = (cfg.export_mode or "bundle").lower()
    if mode not in SUPPORTED_MODES:
        raise ValueError(f"Unsupported export_mode '{mode}'. Choose from {SUPPORTED_MODES}.")

    cfg.profile = (cfg.profile or "reasoning").lower()
    cfg.quantization = (cfg.quantization or "Q4_K_M").upper()
    if cfg.quantization not in SUPPORTED_QUANTS:
        raise ValueError(f"Unsupported quantization '{cfg.quantization}'. Choose from {SUPPORTED_QUANTS}.")

    if not cfg.export_name:
        cfg.export_name = _sanitize_slug(f"mind-reasoner-gen-{gen_num}-{cfg.profile}")
    else:
        cfg.export_name = _sanitize_slug(cfg.export_name)

    # Resolve LoRA adapter path
    if cfg.adapter_path.strip():
        adapter_dir = Path(cfg.adapter_path.strip())
        if not adapter_dir.is_absolute():
            adapter_dir = (ROOT_DIR / adapter_dir).resolve()
    else:
        adapter_dir = resolve_adapter_path(cfg.profile).resolve()

    adapter_exists = (adapter_dir / "adapter_config.json").exists()

    # Step 1: Fix / align `evolution/Modelfile` adapter path
    _log("prepare", 10, f"Preparing export '{cfg.export_name}' (mode={mode}, profile={cfg.profile}, gen={gen_name})")
    if cfg.fix_modelfile_adapter:
        generate_ollama_modelfile(
            generation_name=gen_name,
            base_model=cfg.base_model_ollama,
            profile=cfg.profile,
            adapter_path=str(adapter_dir),
        )
        _log("prepare", 15, f"Aligned evolution/Modelfile adapter path -> {adapter_dir} (found={adapter_exists})")

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    bundle_dir = EXPORTS_DIR / cfg.export_name
    bundle_dir.mkdir(parents=True, exist_ok=True)

    # Optional: copy trained adapter into bundle
    bundled_adapter_rel: Optional[str] = None
    if cfg.include_adapter and adapter_exists:
        dest_adapter = bundle_dir / "adapter"
        if dest_adapter.exists():
            shutil.rmtree(dest_adapter)
        shutil.copytree(adapter_dir, dest_adapter)
        bundled_adapter_rel = "./adapter"
        _log("adapter", 22, f"Copied trained LoRA adapter into bundle: {dest_adapter}")
    elif adapter_exists:
        _log("adapter", 20, f"Detected trained LoRA adapter at {adapter_dir} (not copied into bundle).")
    else:
        _log("adapter", 20, f"No trained LoRA weights found yet at {adapter_dir}. Proceeding with {mode} mode.")

    # Step 2: Optional LoRA Merge & GGUF Conversion
    merged_dir: Optional[Path] = None
    gguf_path: Optional[Path] = None

    if mode in ("merge_only", "full_gguf"):
        merged_dir = _merge_lora_to_hf(
            base_model_hf=cfg.base_model_hf,
            adapter_dir=adapter_dir,
            merged_out_dir=bundle_dir / "merged_hf",
            log=_log,
        )

    if mode == "full_gguf":
        assert merged_dir is not None
        gguf_path = _convert_and_quantize_gguf(
            merged_dir=merged_dir,
            bundle_dir=bundle_dir,
            export_name=cfg.export_name,
            quantization=cfg.quantization,
            llama_cpp_dir=cfg.llama_cpp_dir,
            keep_f16_gguf=cfg.keep_f16_gguf,
            log=_log,
        )

    # Step 3: Optional dataset copy
    cot_file = ROOT_DIR / "datasets" / "fine_tune_cot.jsonl"
    cot_samples = 0
    if cot_file.exists():
        with open(cot_file, "r", encoding="utf-8") as f:
            cot_samples = sum(1 for ln in f if ln.strip())
        if cfg.include_dataset:
            shutil.copy2(cot_file, bundle_dir / "fine_tune_cot.jsonl")
            _log("bundle", 86, f"Bundled fine_tune_cot.jsonl ({cot_samples} verified CoT traces).")

    # Step 4: Write Bundle Modelfile, HF Model Card, Publish Scripts, and Export Manifest
    modelfile_text = _build_bundle_modelfile(
        generation_name=gen_name,
        cfg=cfg,
        gguf_filename=gguf_path.name if gguf_path else None,
        bundled_adapter_rel=bundled_adapter_rel,
    )
    (bundle_dir / "Modelfile").write_text(modelfile_text, encoding="utf-8")

    readme_text = _build_hf_model_card(
        generation_name=gen_name,
        gen_num=gen_num,
        cfg=cfg,
        gguf_filename=gguf_path.name if gguf_path else None,
        has_adapter=bool(bundled_adapter_rel),
        has_merged=bool(merged_dir),
        cot_samples=cot_samples,
    )
    (bundle_dir / "README.md").write_text(readme_text, encoding="utf-8")

    commands = _build_push_scripts(bundle_dir, cfg)
    _log("bundle", 90, f"Wrote Modelfile, Hugging Face README.md, push_to_hub.py, and publish scripts to {bundle_dir}")

    # Step 5: Optional Local `ollama create` / `ollama push` / Hugging Face Upload
    ollama_create_out = None
    if cfg.run_ollama_create:
        ollama_bin = shutil.which("ollama")
        if not ollama_bin:
            raise FileNotFoundError("`ollama` CLI was not found on PATH; cannot run `ollama create`.")
        _log("ollama", 93, f"Running `ollama create {cfg.ollama_tag} -f Modelfile`...")
        proc = subprocess.run(
            [ollama_bin, "create", cfg.ollama_tag, "-f", "Modelfile"],
            cwd=str(bundle_dir),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"`ollama create` failed: {(proc.stderr or proc.stdout)[-500:]}")
        ollama_create_out = (proc.stdout or proc.stderr or "Created").strip()
        _log("ollama", 95, f"Created Ollama model '{cfg.ollama_tag}'.")

    if cfg.push_to_ollama:
        ollama_bin = shutil.which("ollama")
        if not ollama_bin:
            raise FileNotFoundError("`ollama` CLI was not found on PATH; cannot run `ollama push`.")
        tag_ok, tag_msg = validate_ollama_tag_for_push(cfg.ollama_tag)
        if not tag_ok:
            raise ValueError(tag_msg)
        _log("ollama", 96, f"Pushing '{cfg.ollama_tag}' to Ollama Registry...")
        proc = subprocess.run([ollama_bin, "push", cfg.ollama_tag], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"`ollama push` failed: {(proc.stderr or proc.stdout)[-500:]}")
        _log("ollama", 97, f"Pushed '{cfg.ollama_tag}' to Ollama Registry.")

    hf_url = None
    if cfg.push_to_hf:
        if not _has_module("huggingface_hub"):
            raise RuntimeError("`huggingface_hub` is not installed (`pip install huggingface_hub`).")
        repo_ok, repo_msg = validate_hf_repo_id(cfg.hf_repo_id)
        if not repo_ok:
            raise ValueError(repo_msg)
        token, token_src = resolve_hf_token()
        if not token:
            raise RuntimeError("Missing HF_API_TOKEN or HF_TOKEN in .env (and no HF CLI cached token) for Hugging Face upload.")
        from huggingface_hub import HfApi  # type: ignore

        _log("hf_upload", 98, f"Uploading bundle to Hugging Face Hub: {cfg.hf_repo_id} (auth={token_src})...")
        api = HfApi(token=token)
        api.create_repo(repo_id=cfg.hf_repo_id, repo_type="model", private=cfg.hf_private, exist_ok=True)
        api.upload_folder(
            folder_path=str(bundle_dir),
            repo_id=cfg.hf_repo_id,
            repo_type="model",
            ignore_patterns=["__pycache__/*"],
        )
        hf_url = f"https://huggingface.co/{cfg.hf_repo_id}"
        _log("hf_upload", 99, f"Uploaded bundle to {hf_url}")

    created_files = sorted(
        set(
            p.relative_to(bundle_dir).as_posix()
            for p in bundle_dir.rglob("*")
            if p.is_file()
        )
        | {"export_manifest.json"}
    )

    export_manifest = {
        "export_name": cfg.export_name,
        "export_mode": mode,
        "generation": gen_name,
        "generation_number": gen_num,
        "profile": cfg.profile,
        "base_model_hf": cfg.base_model_hf,
        "base_model_ollama": cfg.base_model_ollama,
        "ollama_tag": cfg.ollama_tag,
        "hf_repo_id": cfg.hf_repo_id,
        "hf_url": hf_url,
        "quantization": cfg.quantization if gguf_path else None,
        "gguf_file": gguf_path.name if gguf_path else None,
        "adapter_bundled": bool(bundled_adapter_rel),
        "merged_hf_bundled": bool(merged_dir),
        "cot_samples": cot_samples,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": created_files,
        "commands": commands,
    }
    (bundle_dir / "export_manifest.json").write_text(json.dumps(export_manifest, indent=2), encoding="utf-8")

    rel_bundle = "./" + bundle_dir.resolve().relative_to(ROOT_DIR.resolve()).as_posix()
    _log("done", 100, f"Export complete! Bundle ready at {rel_bundle}")

    return {
        "status": "completed",
        "bundle_dir": rel_bundle,
        "bundle_abs_dir": str(bundle_dir.resolve()),
        "manifest": export_manifest,
        "commands": commands,
        "ollama_create_output": ollama_create_out,
        "hf_url": hf_url,
        "files": created_files,
        "logs": logs,
    }


# =============================================================================
# Async Background Job Manager (for Mission Control UI)
# =============================================================================

class ExportJobManager:
    def __init__(self):
        self._lock = threading.Lock()
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._latest_job_id: Optional[str] = None

    def start_job(self, cfg: ExportConfig) -> Dict[str, Any]:
        job_id = str(uuid.uuid4())[:8]
        job = {
            "job_id": job_id,
            "status": "running",
            "stage": "starting",
            "progress": 5,
            "started_at": time.time(),
            "finished_at": None,
            "config": cfg.to_dict(),
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] [START] Export job {job_id} queued (mode={cfg.export_mode})."],
            "result": None,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = job
            self._latest_job_id = job_id

        def _worker():
            def _progress(stage: str, pct: int, line: str):
                with self._lock:
                    j = self._jobs[job_id]
                    j["stage"] = stage
                    j["progress"] = pct
                    j["logs"].append(line)

            try:
                res = run_export(cfg, on_progress=_progress)
                with self._lock:
                    j = self._jobs[job_id]
                    j["status"] = "completed"
                    j["stage"] = "done"
                    j["progress"] = 100
                    j["finished_at"] = time.time()
                    j["result"] = res
            except Exception as e:
                with self._lock:
                    j = self._jobs[job_id]
                    j["status"] = "failed"
                    j["stage"] = "error"
                    j["finished_at"] = time.time()
                    j["error"] = str(e)
                    j["logs"].append(f"[{datetime.now().strftime('%H:%M:%S')}] [ERROR] {e}")

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        return {"job_id": job_id, "status": "running"}

    def get_job(self, job_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            target = job_id or self._latest_job_id
            if not target or target not in self._jobs:
                return None
            j = dict(self._jobs[target])
            j["logs"] = list(j["logs"])
            return j


export_job_manager = ExportJobManager()


# =============================================================================
# One-Click Setup & LoRA Training Shortcut Runners (for Mission Control Modal)
# =============================================================================

_TQDM_STEP_RE = re.compile(
    r"(\d+)%\|[^|]*\|\s*(\d+)/(\d+)\s*\[([^<\]]+)<([^,\]]+)(?:,\s*([^\]]+))?\]"
)
_LOSS_RE = re.compile(r"['\"]loss['\"]\s*:\s*['\"]?([0-9.eE+-]+)['\"]?")
_ACC_RE = re.compile(r"['\"]mean_token_accuracy['\"]\s*:\s*['\"]?([0-9.eE+-]+)['\"]?")


def _parse_training_line(line: str, state: Dict[str, Any]) -> Tuple[str, int]:
    """Parses live `tqdm` step progress and TRL loss/accuracy logs into `(stage_label, pct)`."""
    m = _TQDM_STEP_RE.search(line)
    if m:
        step = int(m.group(2))
        total = max(1, int(m.group(3)))
        eta = m.group(5).strip()
        speed = (m.group(6) or "").strip()
        # Only track optimizer training loops (ignore tiny 1/1 or 5/5 shard-load bars once training starts,
        # or map shard loading to 5-15% and real training steps to 15-98%)
        if "Loading checkpoint shards" in line or "Fetching" in line or "Map" in line:
            shard_pct = 8 + int(10 * step / total)
            state["pct"] = max(state.get("pct", 5), min(18, shard_pct))
            state["stage"] = f"loading_model ({step}/{total})"
            return state["stage"], state["pct"]

        raw_pct = (step / total) * 100.0
        state["step"] = step
        state["total"] = total
        state["eta"] = eta
        state["speed"] = speed
        state["pct"] = max(1, min(99, int(round(raw_pct))))

    lm = _LOSS_RE.search(line)
    if lm:
        try:
            state["loss"] = f"{float(lm.group(1)):.4f}"
        except Exception:
            state["loss"] = lm.group(1)
    am = _ACC_RE.search(line)
    if am:
        try:
            state["acc"] = f"{float(am.group(1)) * 100:.1f}%"
        except Exception:
            pass

    if state.get("total"):
        parts = [f"Step {state['step']:,}/{state['total']:,}"]
        if state.get("eta"):
            parts.append(f"ETA {state['eta']}")
        if state.get("speed"):
            parts.append(state["speed"])
        if state.get("loss"):
            parts.append(f"loss {state['loss']}")
        if state.get("acc"):
            parts.append(f"acc {state['acc']}")
        state["stage"] = " | ".join(parts)
    return state.get("stage", "train_lora"), int(state.get("pct", 10))


def _stream_subprocess(
    cmd: List[str],
    cwd: Path,
    env: Optional[Dict[str, str]],
    stage: str,
    pct: int,
    on_progress: Callable[[str, int, str], None],
    register_proc: Optional[Callable[[Optional[subprocess.Popen]], None]] = None,
    line_parser: Optional[Callable[[str], Tuple[str, int]]] = None,
) -> int:
    """Runs a subprocess and streams merged stdout/stderr lines live to `on_progress`."""
    run_env = dict(os.environ if env is None else env)
    run_env.setdefault("PYTHONUTF8", "1")
    run_env.setdefault("PYTHONIOENCODING", "utf-8")

    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=run_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    if register_proc:
        register_proc(proc)
    try:
        assert proc.stdout is not None
        for raw_line in proc.stdout:
            line = raw_line.rstrip()
            if line:
                cur_stage, cur_pct = line_parser(line) if line_parser else (stage, pct)
                on_progress(cur_stage, cur_pct, line)
        return proc.wait()
    finally:
        if register_proc:
            register_proc(None)


def _select_llama_cpp_asset(assets: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Selects the best pre-built llama.cpp release archive for the current OS/arch."""
    sys_name = platform.system().lower()
    machine = platform.machine().lower()
    is_arm = "arm" in machine or "aarch64" in machine

    if sys_name == "windows":
        patterns = [
            r"llama-.*-bin-win-cpu-x64\.zip$",
            r"llama-.*-bin-win-avx2-x64\.zip$",
            r"llama-.*-bin-win-vulkan-x64\.zip$",
            r"llama-.*-bin-win-.*x64\.zip$",
        ]
    elif sys_name == "darwin":
        patterns = [
            r"llama-.*-bin-macos-arm64\.(zip|tar\.gz)$" if is_arm else r"llama-.*-bin-macos-x64\.(zip|tar\.gz)$",
            r"llama-.*-bin-macos-.*\.(zip|tar\.gz)$",
        ]
    else:
        patterns = [
            r"llama-.*-bin-ubuntu-x64\.(zip|tar\.gz)$",
            r"llama-.*-bin-linux-.*x64\.(zip|tar\.gz)$",
        ]

    for pat in patterns:
        for asset in assets:
            name = str(asset.get("name") or "")
            if re.search(pat, name, re.IGNORECASE):
                return asset
    return None


def install_ml_packages(
    install_cuda_torch: bool = True,
    cuda_index: str = "cu124",
    on_progress: Callable[[str, int, str], None] = lambda s, p, m: None,
    register_proc: Optional[Callable[[Optional[subprocess.Popen]], None]] = None,
) -> Dict[str, Any]:
    """Installs PyTorch (optional CUDA wheel) and `requirements-evolution.txt` via pip."""
    if not REQUIREMENTS_EVOLUTION_FILE.exists():
        raise FileNotFoundError(f"Missing {REQUIREMENTS_EVOLUTION_FILE}.")

    safe_cuda = re.sub(r"[^a-z0-9]", "", (cuda_index or "cu124").lower()) or "cu124"

    if install_cuda_torch:
        torch_url = f"https://download.pytorch.org/whl/{safe_cuda}"
        torch_pkgs = ["torch"]
        if _has_dist("torchvision"):
            torch_pkgs.append("torchvision")
        if _has_dist("torchaudio"):
            torch_pkgs.append("torchaudio")
        on_progress("pip_torch", 15, f"Installing/upgrading PyTorch CUDA wheel ({', '.join(torch_pkgs)} from {torch_url})...")
        rc = _stream_subprocess(
            [sys.executable, "-m", "pip", "install", "--upgrade", *torch_pkgs, "--index-url", torch_url],
            cwd=ROOT_DIR,
            env=None,
            stage="pip_torch",
            pct=35,
            on_progress=on_progress,
            register_proc=register_proc,
        )
        if rc != 0:
            raise RuntimeError(f"PyTorch CUDA installation failed (exit code {rc}).")

    on_progress("pip_evolution", 55, f"Installing packages from {REQUIREMENTS_EVOLUTION_FILE.name}...")
    rc2 = _stream_subprocess(
        [sys.executable, "-m", "pip", "install", "--upgrade", "-r", str(REQUIREMENTS_EVOLUTION_FILE)],
        cwd=ROOT_DIR,
        env=None,
        stage="pip_evolution",
        pct=85,
        on_progress=on_progress,
        register_proc=register_proc,
    )
    if rc2 != 0:
        raise RuntimeError(f"`pip install -r requirements-evolution.txt` failed (exit code {rc2}).")

    importlib.invalidate_caches()
    on_progress(
        "done",
        100,
        "ML / PEFT / GGUF Python packages installed! Note: If PyTorch was upgraded while the server was running, restart `web/server.py` once to reload CUDA DLLs.",
    )
    return {"installed": True, "cuda_torch": install_cuda_torch, "cuda_index": safe_cuda}


def install_llama_cpp(
    on_progress: Callable[[str, int, str], None] = lambda s, p, m: None,
    register_proc: Optional[Callable[[Optional[subprocess.Popen]], None]] = None,
) -> Dict[str, Any]:
    """
    Downloads the latest pre-built `ggml-org/llama.cpp` release archive (containing
    `llama-quantize.exe`) plus `convert_hf_to_gguf.py` into `evolution/llama.cpp/`.
    Zero C++ compilation required.
    """
    LLAMA_CPP_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    headers = {
        "User-Agent": "CognitiveReasoningEngine-Exporter/1.1",
        "Accept": "application/vnd.github+json",
    }

    on_progress("llama_release", 10, "Querying latest ggml-org/llama.cpp release on GitHub...")
    with httpx.Client(timeout=60.0, follow_redirects=True, headers=headers) as client:
        rel_resp = client.get("https://api.github.com/repos/ggml-org/llama.cpp/releases/latest")
        rel_resp.raise_for_status()
        release = rel_resp.json()
        tag = str(release.get("tag_name") or "master")
        assets = release.get("assets") or []

        asset = _select_llama_cpp_asset(assets)
        if not asset:
            raise RuntimeError(
                f"Could not find a matching pre-built llama.cpp archive for {platform.system()} ({platform.machine()}) in release {tag}."
            )

        asset_name = str(asset["name"])
        download_url = str(asset["browser_download_url"])
        size_mb = round(float(asset.get("size") or 0) / (1024 * 1024), 1)
        on_progress("llama_download", 25, f"Downloading {asset_name} ({size_mb} MB) from release {tag}...")

        archive_path = LLAMA_CPP_LOCAL_DIR / asset_name
        with client.stream("GET", download_url) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0)
            downloaded = 0
            with open(archive_path, "wb") as f:
                for chunk in r.iter_bytes(chunk_size=262144):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0 and downloaded % (4 * 1024 * 1024) < 262144:
                        pct = 25 + int(40 * downloaded / total)
                        on_progress("llama_download", min(65, pct), f"Downloaded {downloaded / (1024*1024):.1f} / {total / (1024*1024):.1f} MB...")

        on_progress("llama_extract", 70, f"Extracting {asset_name} into {LLAMA_CPP_LOCAL_DIR}...")
        if asset_name.lower().endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                zf.extractall(LLAMA_CPP_LOCAL_DIR)
        elif asset_name.lower().endswith(".tar.gz"):
            with tarfile.open(archive_path, "r:gz") as tf:
                tf.extractall(LLAMA_CPP_LOCAL_DIR)
        try:
            archive_path.unlink()
        except Exception:
            pass

        # Download convert_hf_to_gguf.py matching this exact release tag
        on_progress("llama_script", 82, f"Downloading convert_hf_to_gguf.py ({tag})...")
        script_urls = [
            f"https://raw.githubusercontent.com/ggml-org/llama.cpp/{tag}/convert_hf_to_gguf.py",
            "https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_hf_to_gguf.py",
        ]
        script_text = None
        for surl in script_urls:
            sresp = client.get(surl)
            if sresp.status_code == 200 and len(sresp.text) > 1000:
                script_text = sresp.text
                break
        if not script_text:
            raise RuntimeError("Failed to download convert_hf_to_gguf.py from ggml-org/llama.cpp.")
        (LLAMA_CPP_LOCAL_DIR / "convert_hf_to_gguf.py").write_text(script_text, encoding="utf-8")

    # Ensure `gguf` Python package is installed for convert_hf_to_gguf.py
    if not (_has_dist("gguf") or _has_module("gguf")):
        on_progress("llama_gguf_py", 90, "Installing `gguf` Python helper library via pip...")
        _stream_subprocess(
            [sys.executable, "-m", "pip", "install", "--upgrade", "gguf", "sentencepiece", "protobuf"],
            cwd=ROOT_DIR,
            env=None,
            stage="llama_gguf_py",
            pct=95,
            on_progress=on_progress,
            register_proc=register_proc,
        )

    tools = find_llama_cpp_tools()
    on_progress(
        "done",
        100,
        f"llama.cpp ({tag}) ready! convert={tools.get('convert_hf_to_gguf')} | quantize={tools.get('llama_quantize')}",
    )
    return {"tag": tag, "asset": asset_name, "tools": tools}


def run_lora_training(
    profile: str = "reasoning",
    base_model_hf: str = "",
    use_4bit: bool = True,
    max_samples: int = 4000,
    epochs: float = 1.0,
    save_steps: int = 100,
    dedup: bool = True,
    on_progress: Callable[[str, int, str], None] = lambda s, p, m: None,
    register_proc: Optional[Callable[[Optional[subprocess.Popen]], None]] = None,
) -> Dict[str, Any]:
    """Regenerates `evolution/train_lora.py` for `profile` and executes QLoRA fine-tuning."""
    cot_file = ROOT_DIR / "datasets" / "fine_tune_cot.jsonl"
    if not cot_file.exists() or cot_file.stat().st_size == 0:
        raise FileNotFoundError(
            "No distilled training dataset found at `datasets/fine_tune_cot.jsonl`. Run cognitive loop cycles first."
        )

    missing = [p for p in ("torch", "transformers", "peft", "trl", "datasets") if not _has_dist(p)]
    if missing:
        raise RuntimeError(
            f"Missing required training package(s): {', '.join(missing)}. Click 'Install ML / PEFT Packages' first."
        )

    clean_profile = (profile or "reasoning").strip().lower()
    on_progress("train_prepare", 2, f"Generating evolution/train_lora.py for profile='{clean_profile}' (max_samples={max_samples}, epochs={epochs}, save_every={save_steps} steps)...")
    generate_lora_training_script(dataset_path=str(cot_file.resolve()), profile=clean_profile)

    env = dict(os.environ)
    env["LORA_PROFILE"] = clean_profile
    env["LORA_USE_4BIT"] = "true" if use_4bit else "false"
    env["LORA_MAX_SAMPLES"] = str(max(0, int(max_samples)))
    env["LORA_EPOCHS"] = str(max(0.1, float(epochs)))
    env["LORA_SAVE_STEPS"] = str(max(10, int(save_steps)))
    env["LORA_DEDUP"] = "true" if dedup else "false"
    env.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    hf_tok, _ = resolve_hf_token()
    if hf_tok and not env.get("HF_TOKEN"):
        env["HF_TOKEN"] = hf_tok
    if base_model_hf.strip():
        env["LORA_BASE_MODEL"] = base_model_hf.strip()
    # Prevent workspace root's `datasets/` folder from shadowing Hugging Face `datasets`
    env.pop("PYTHONPATH", None)

    progress_state: Dict[str, Any] = {"stage": "initializing_trainer", "pct": 4}
    on_progress("initializing_trainer", 4, f"Launching QLoRA training (`python -u evolution/train_lora.py`, base={env.get('LORA_BASE_MODEL', DEFAULT_HF_BASE)})...")
    rc = _stream_subprocess(
        [sys.executable, "-u", str(EVOLUTION_DIR / "train_lora.py")],
        cwd=ROOT_DIR,
        env=env,
        stage="train_lora",
        pct=4,
        on_progress=on_progress,
        register_proc=register_proc,
        line_parser=lambda ln: _parse_training_line(ln, progress_state),
    )
    if rc != 0:
        raise RuntimeError(f"LoRA training exited with code {rc}. Check logs above for details.")

    # Align evolution/Modelfile to the newly trained adapter!
    manifest = load_manifest()
    gen_name = manifest.get("current_generation", "Mind-Gen-0")
    adapter_dir = resolve_adapter_path(clean_profile)
    generate_ollama_modelfile(gen_name, profile=clean_profile, adapter_path=str(adapter_dir))
    on_progress("done", 100, f"LoRA training complete! Adapter saved at {adapter_dir} and linked in evolution/Modelfile.")
    return {"profile": clean_profile, "adapter_dir": str(adapter_dir)}


class SetupJobManager:
    """Async background runner for ML package install, llama.cpp download, and LoRA training."""

    def __init__(self):
        self._lock = threading.Lock()
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._procs: Dict[str, Optional[subprocess.Popen]] = {}
        self._latest_job_id: Optional[str] = None

    def start_job(self, action: str, options: Dict[str, Any]) -> Dict[str, Any]:
        if action not in ("install_ml", "install_llama_cpp", "train_lora"):
            raise ValueError(f"Unsupported setup action '{action}'.")

        job_id = str(uuid.uuid4())[:8]
        profile = str(options.get("profile") or "reasoning").strip().lower()
        job = {
            "job_id": job_id,
            "action": action,
            "profile": profile,
            "status": "running",
            "stage": "starting",
            "progress": 2,
            "started_at": time.time(),
            "finished_at": None,
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] [START] Setup action '{action}' started (job {job_id})."],
            "result": None,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = job
            self._procs[job_id] = None
            self._latest_job_id = job_id

        def _worker():
            def _progress(stage: str, pct: int, line: str):
                with self._lock:
                    j = self._jobs[job_id]
                    j["stage"] = stage
                    j["progress"] = pct
                    ts = datetime.now().strftime("%H:%M:%S")
                    j["logs"].append(line if line.startswith("[") else f"[{ts}] {line}")
                    if len(j["logs"]) > 400:
                        j["logs"] = j["logs"][-400:]

            def _reg_proc(p: Optional[subprocess.Popen]):
                with self._lock:
                    self._procs[job_id] = p

            try:
                if action == "install_ml":
                    res = install_ml_packages(
                        install_cuda_torch=bool(options.get("install_cuda_torch", True)),
                        cuda_index=str(options.get("cuda_index") or "cu124"),
                        on_progress=_progress,
                        register_proc=_reg_proc,
                    )
                elif action == "install_llama_cpp":
                    res = install_llama_cpp(on_progress=_progress, register_proc=_reg_proc)
                else:
                    res = run_lora_training(
                        profile=profile,
                        base_model_hf=str(options.get("base_model_hf") or ""),
                        use_4bit=bool(options.get("use_4bit", True)),
                        max_samples=int(options.get("max_samples", 4000)),
                        epochs=float(options.get("epochs", 1)),
                        save_steps=int(options.get("save_steps", 100)),
                        dedup=bool(options.get("dedup", True)),
                        on_progress=_progress,
                        register_proc=_reg_proc,
                    )

                with self._lock:
                    j = self._jobs[job_id]
                    if j["status"] != "cancelled":
                        j["status"] = "completed"
                        j["stage"] = "done"
                        j["progress"] = 100
                        j["finished_at"] = time.time()
                        j["result"] = res
            except Exception as e:
                with self._lock:
                    j = self._jobs[job_id]
                    if j["status"] != "cancelled":
                        j["status"] = "failed"
                        j["stage"] = "error"
                        j["finished_at"] = time.time()
                        j["error"] = str(e)
                        j["logs"].append(f"[{datetime.now().strftime('%H:%M:%S')}] [ERROR] {e}")

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        return {"job_id": job_id, "action": action, "status": "running"}

    def cancel_job(self, job_id: str, force: bool = False) -> Dict[str, Any]:
        with self._lock:
            j = self._jobs.get(job_id)
            if not j:
                return {"status": "not_found"}
            proc = self._procs.get(job_id)
            action = j.get("action")
            profile = j.get("profile") or "reasoning"
            already_stopping = j.get("status") == "stopping"

            # Graceful Save & Stop on first click for train_lora jobs!
            if action == "train_lora" and not force and not already_stopping and proc is not None and proc.poll() is None:
                stop_dir = CHECKPOINTS_DIR / profile
                stop_dir.mkdir(parents=True, exist_ok=True)
                (stop_dir / ".stop_requested").write_text("stop", encoding="utf-8")
                j["status"] = "stopping"
                j["stage"] = "saving_adapter_and_stopping"
                j["logs"].append(
                    f"[{datetime.now().strftime('%H:%M:%S')}] [STOP] Graceful Save & Stop requested — finishing current step and saving final_adapter (click again to force-kill)."
                )
                return {"job_id": job_id, "status": "stopping"}

            j["status"] = "cancelled"
            j["stage"] = "cancelled"
            j["finished_at"] = time.time()
            j["logs"].append(f"[{datetime.now().strftime('%H:%M:%S')}] [CANCEL] Job terminated by user.")

        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=4)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        return {"job_id": job_id, "status": "cancelled"}

    def get_job(self, job_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            target = job_id or self._latest_job_id
            if not target or target not in self._jobs:
                return None
            j = dict(self._jobs[target])
            j["logs"] = list(j["logs"])
            return j


setup_job_manager = SetupJobManager()


# =============================================================================
# CLI Entry Point
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Export evolved Mind-Reasoner model to Ollama / Hugging Face bundle.")
    parser.add_argument("--mode", choices=SUPPORTED_MODES, default="bundle", help="Export pipeline mode")
    parser.add_argument("--profile", default="reasoning", help="LoRA specialization profile (reasoning|tools|coding)")
    parser.add_argument("--adapter-path", default="", help="Override path to trained LoRA adapter directory")
    parser.add_argument("--base-model-hf", default=DEFAULT_HF_BASE, help="Base Hugging Face model ID")
    parser.add_argument("--base-model-ollama", default=DEFAULT_OLLAMA_BASE, help="Base Ollama model tag")
    parser.add_argument("--export-name", default="", help="Name for the export folder under evolution/exports/")
    parser.add_argument("--ollama-tag", default="mind-reasoner:latest", help="Target Ollama model tag")
    parser.add_argument("--hf-repo-id", default="", help="Target Hugging Face repo ID (e.g. MindxCorp/mind-reasoner-14b-gguf)")
    parser.add_argument("--quant", choices=SUPPORTED_QUANTS, default="Q4_K_M", help="GGUF quantization type")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--num-ctx", type=int, default=8192)
    parser.add_argument("--llama-cpp-dir", default="", help="Path to local llama.cpp directory")
    parser.add_argument("--include-dataset", action="store_true", help="Copy fine_tune_cot.jsonl into the bundle")
    parser.add_argument("--ollama-create", action="store_true", help="Run `ollama create` locally after export")
    parser.add_argument("--ollama-push", action="store_true", help="Run `ollama push` after creating model")
    parser.add_argument("--push-hf", action="store_true", help="Upload bundle to Hugging Face Hub")
    parser.add_argument("--hf-private", action="store_true", help="Create Hugging Face repo as private")
    parser.add_argument("--keep-f16", action="store_true", help="Keep intermediate F16 GGUF after quantizing")
    parser.add_argument("--inspect", action="store_true", help="Print export environment readiness JSON and exit")
    args = parser.parse_args()

    if args.inspect:
        print(json.dumps(inspect_export_environment(), indent=2))
        return

    cfg = ExportConfig(
        export_mode=args.mode,
        profile=args.profile,
        adapter_path=args.adapter_path,
        base_model_hf=args.base_model_hf,
        base_model_ollama=args.base_model_ollama,
        export_name=args.export_name,
        ollama_tag=args.ollama_tag,
        hf_repo_id=args.hf_repo_id,
        quantization=args.quant,
        temperature=args.temperature,
        num_ctx=args.num_ctx,
        llama_cpp_dir=args.llama_cpp_dir,
        include_dataset=args.include_dataset,
        run_ollama_create=args.ollama_create,
        push_to_ollama=args.ollama_push,
        push_to_hf=args.push_hf,
        hf_private=args.hf_private,
        keep_f16_gguf=args.keep_f16,
    )

    result = run_export(cfg, on_progress=lambda stage, pct, line: print(f"[{pct:3d}%] {line}"))
    print("\nExport Summary:")
    print(json.dumps({k: v for k, v in result.items() if k != "logs"}, indent=2))


if __name__ == "__main__":
    main()
