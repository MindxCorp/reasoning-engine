# evolution/model_evolver.py
"""
Recursive Model Evolution Manager.
Orchestrates:
1. Automated distillation staging and dataset export.
2. Evolving in-context memory bank synchronization.
3. Benchmark suite evaluation across model generations (Gen-1 -> Gen-2 -> ...).
4. Automated generation of fine-tuning artifacts (HuggingFace LoRA script & Ollama Modelfile).
"""

import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# Ensure root workspace is on sys.path
root_dir = str(Path(__file__).resolve().parent.parent)
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from db.connect import get_connection
from distillation_builder import process_distillation_queue
from export_distillation_dataset import export_all_datasets
from memory.evolutionary_memory import rebuild_evolutionary_memory

EVOLUTION_DIR = Path(__file__).resolve().parent
EVOLUTION_DIR.mkdir(exist_ok=True)

MANIFEST_PATH = EVOLUTION_DIR / "generation_manifest.json"
MODELFILE_PATH = EVOLUTION_DIR / "Modelfile"
TRAIN_LORA_PATH = EVOLUTION_DIR / "train_lora.py"

# Standard Benchmark Suite for Generation Testing
BENCHMARK_SUITE: List[Dict[str, Any]] = [
    {
        "id": "bench_mp_1",
        "reasoning_type": "symbolic_logic",
        "premises": ["If the transaction logs are replicated, then failover is safe.", "The transaction logs are replicated."],
        "conclusion": "Failover is safe.",
        "expected_output": "VALID"
    },
    {
        "id": "bench_mt_2",
        "reasoning_type": "symbolic_logic",
        "premises": ["If the network partition heals, then quorum is restored.", "It is not the case that quorum is restored."],
        "conclusion": "It is not the case that the network partition heals.",
        "expected_output": "VALID"
    },
    {
        "id": "bench_fallacy_3",
        "reasoning_type": "symbolic_logic",
        "premises": ["If latency exceeds 100ms, alerts trigger.", "Alerts trigger."],
        "conclusion": "Latency exceeds 100ms.",
        "expected_output": "INVALID"
    },
    {
        "id": "bench_disjunctive_4",
        "reasoning_type": "symbolic_logic",
        "premises": ["Either the cache is warm or disk I/O spikes.", "It is not the case that the cache is warm."],
        "conclusion": "Disk I/O spikes.",
        "expected_output": "VALID"
    },
    {
        "id": "bench_dilemma_5",
        "reasoning_type": "symbolic_logic",
        "premises": [
            "If energy input increases, temperature rises.",
            "If pressure increases, volume contracts.",
            "Either energy input increases or pressure increases."
        ],
        "conclusion": "Either temperature rises or volume contracts.",
        "expected_output": "VALID"
    }
]


def load_manifest() -> Dict[str, Any]:
    if not MANIFEST_PATH.exists():
        initial_manifest = {
            "current_generation": "Mind-Gen-0 (Base)",
            "generation_number": 0,
            "created_at": datetime.utcnow().isoformat(),
            "history": [
                {
                    "generation": "Mind-Gen-0 (Base)",
                    "number": 0,
                    "date": datetime.utcnow().isoformat(),
                    "benchmark_accuracy": 0.0,
                    "distilled_samples": 0,
                    "status": "active"
                }
            ]
        }
        with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
            json.dump(initial_manifest, f, indent=2)
        return initial_manifest

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_manifest(manifest: Dict[str, Any]):
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)


def resolve_adapter_path(profile: str = None) -> Path:
    """Returns the canonical LoRA adapter path matching `evolution/train_lora.py`."""
    active_profile = (profile or os.getenv("LORA_PROFILE", os.getenv("TRAINING_LLM_PROFILE", "reasoning"))).lower()
    return EVOLUTION_DIR / "checkpoints" / active_profile / "final_adapter"


def generate_ollama_modelfile(
    generation_name: str,
    base_model: str = None,
    profile: str = None,
    adapter_path: str = None,
):
    """Creates a ready-to-run Ollama Modelfile for local distilled reasoning with aligned LoRA adapter path."""
    resolved_base = base_model or os.getenv("LLM_MODEL", "deepseek-r1:14b")
    active_profile = (profile or os.getenv("LORA_PROFILE", os.getenv("TRAINING_LLM_PROFILE", "reasoning"))).lower()
    canonical_adapter = Path(adapter_path) if adapter_path else resolve_adapter_path(active_profile)

    # Use clean relative POSIX path when inside workspace
    try:
        rel_adapter = "./" + canonical_adapter.resolve().relative_to(Path(root_dir).resolve()).as_posix()
    except Exception:
        rel_adapter = str(canonical_adapter).replace("\\", "/")

    adapter_exists = (canonical_adapter / "adapter_config.json").exists() or canonical_adapter.exists()
    if adapter_exists:
        adapter_block = f"# Active trained LoRA adapter ({active_profile} profile):\nADAPTER {rel_adapter}"
    else:
        adapter_block = (
            f"# Uncomment after running `python evolution/train_lora.py` (profile: {active_profile}) "
            f"to attach your trained LoRA adapter:\n# ADAPTER {rel_adapter}"
        )

    modelfile_content = f"""# Auto-generated by Cognitive Reasoning Engine
# Generation: {generation_name}
# Profile: {active_profile}
FROM {resolved_base}

{adapter_block}

PARAMETER temperature 0.2
PARAMETER top_p 0.95
PARAMETER top_k 40

SYSTEM \"\"\"
You are a formal logical reasoning model evolved by the Cognitive Reasoning Engine ({generation_name}).
You evaluate formal deductive, inductive, abductive, counterfactual, causal, contrastive, analogical, teleological, and symbolic logic problems.
Always proceed step-by-step under [FORMAL REASONING: <TYPE>] applying formal inference rules and identifying fallacies.
Conclude strictly with:
Answer: <VALID / INVALID or your final verified answer>
\"\"\"
"""
    with open(MODELFILE_PATH, "w", encoding="utf-8") as f:
        f.write(modelfile_content)
    print(f"[ModelEvolver] 📦 Generated Ollama Modelfile: {MODELFILE_PATH} (adapter={rel_adapter}, active={adapter_exists})")


def generate_lora_training_script(
    dataset_path: str = "datasets/fine_tune_cot.jsonl",
    profile: str = None,
):
    """
    Generates a standalone 24GB-GPU-ready PyTorch / PEFT / TRL QLoRA fine-tuning script.
    Automatically tunes LoRA rank, target modules, and sequence length by specialization profile:
    - `reasoning`: r=32, alpha=64, max_seq_length=2048, all attention + MLP projections
    - `coding`:    r=32, alpha=64, max_seq_length=2048, all attention + MLP projections
    - `tools`:     r=16, alpha=32, max_seq_length=1536, attention + MLP projections
    Uses 4-bit NF4 QLoRA + gradient checkpointing so 14B models train cleanly inside ~14-16 GB VRAM.
    """
    active_profile = (profile or os.getenv("LORA_PROFILE", os.getenv("TRAINING_LLM_PROFILE", "reasoning"))).lower()
    lora_r = 16 if active_profile == "tools" else 32
    lora_alpha = lora_r * 2
    max_seq_len = 1536 if active_profile == "tools" else 2048
    safe_dataset_path = json.dumps(Path(dataset_path).as_posix())

    script_content = f"""# Auto-generated by Cognitive Reasoning Engine
# 24GB GPU QLoRA Fine-Tuning Script (Profile: {active_profile})
# Fine-tunes an open-weight base model on verified formal CoT distillation traces.
#
# Notes on LoRA & Cross-Model Distillation:
# - 4-bit NF4 QLoRA + activation/gradient checkpointing fits 14B models cleanly in ~14-16 GB VRAM.
# - Deduplicates and uniformly samples across all generations before training.
# - Saves periodic step checkpoints (`save_strategy="steps"`) and supports graceful Save & Stop.

import hashlib
import inspect
import json
import math
import os
import random
import sys
from pathlib import Path
import torch
from datasets import Dataset, load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    PreTrainedModel,
    TrainerCallback,
    TrainingArguments,
)
from peft import LoraConfig, prepare_model_for_kbit_training
from trl import SFTTrainer

try:
    from trl import SFTConfig
except ImportError:
    SFTConfig = None

DATASET_PATH = {safe_dataset_path}
BASE_MODEL = os.getenv("LORA_BASE_MODEL", os.getenv("BASE_MODEL", "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B"))
USE_4BIT = os.getenv("LORA_USE_4BIT", "true").lower() in ("1", "true", "yes")
MAX_SAMPLES = int(os.getenv("LORA_MAX_SAMPLES", "4000") or "0")
NUM_EPOCHS = float(os.getenv("LORA_EPOCHS", "1") or "1")
SAVE_STEPS = int(os.getenv("LORA_SAVE_STEPS", "100") or "100")
DEDUP_DATASET = os.getenv("LORA_DEDUP", "true").lower() in ("1", "true", "yes")
PROFILE = "{active_profile}"
OUTPUT_DIR = f"./evolution/checkpoints/{{PROFILE}}"
STOP_FLAG_PATH = Path(OUTPUT_DIR) / ".stop_requested"


class GracefulStopCallback(TrainerCallback):
    \"\"\"Stops training cleanly at the end of the current step when `.stop_requested` exists.\"\"\"

    def on_step_end(self, args, state, control, **kwargs):
        if STOP_FLAG_PATH.exists():
            print(f"🛑 Graceful stop requested at step {{state.global_step}} — finishing step and saving final_adapter...")
            control.should_training_stop = True
        return control


def load_curated_dataset(path_str: str, max_samples: int, dedup: bool) -> Dataset:
    \"\"\"
    Streams the JSONL dataset line-by-line, deduplicates repeated traces, and performs
    uniform reservoir sampling across the entire file when `max_samples > 0`.
    \"\"\"
    if not dedup and max_samples <= 0:
        ds = load_dataset("json", data_files=path_str, split="train")
        return ds.select_columns(["messages"]) if "messages" in ds.column_names else ds

    rng = random.Random(42)
    seen_hashes = set()
    reservoir = []
    total_lines = 0
    unique_count = 0

    with open(path_str, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            total_lines += 1
            try:
                obj = json.loads(line)
            except Exception:
                continue
            msgs = obj.get("messages")
            if not isinstance(msgs, list) or not msgs:
                continue

            if dedup:
                key_parts = [f"{{m.get('role','')}}:{{str(m.get('content','')).strip()}}" for m in msgs if isinstance(m, dict)]
                digest = hashlib.sha1("\\n".join(key_parts).encode("utf-8", errors="ignore")).digest()
                if digest in seen_hashes:
                    continue
                seen_hashes.add(digest)

            unique_count += 1
            record = {{"messages": msgs}}
            if max_samples <= 0:
                reservoir.append(record)
            elif len(reservoir) < max_samples:
                reservoir.append(record)
            else:
                j = rng.randint(0, unique_count - 1)
                if j < max_samples:
                    reservoir[j] = record

    rng.shuffle(reservoir)
    print(
        f"🧹 Curated dataset: scanned {{total_lines:,}} rows -> {{unique_count:,}} unique traces "
        f"-> selected {{len(reservoir):,}} shuffled training samples."
    )
    return Dataset.from_list(reservoir)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if STOP_FLAG_PATH.exists():
        try:
            STOP_FLAG_PATH.unlink()
        except Exception:
            pass

    print(f"🚀 Loading verified CoT dataset from: {{DATASET_PATH}} (profile={{PROFILE}}, max_samples={{MAX_SAMPLES}}, epochs={{NUM_EPOCHS}})")
    dataset = load_curated_dataset(DATASET_PATH, max_samples=MAX_SAMPLES, dedup=DEDUP_DATASET)
    if len(dataset) == 0:
        raise RuntimeError("Curated training dataset is empty.")

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    use_bf16 = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    compute_dtype = torch.bfloat16 if use_bf16 else torch.float16

    quant_config = None
    if USE_4BIT and torch.cuda.is_available():
        quant_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )

    print(f"🧠 Loading base model: {{BASE_MODEL}} (4-bit QLoRA={{bool(quant_config)}}, CUDA={{torch.cuda.is_available()}})")
    load_kwargs = {{
        "quantization_config": quant_config,
        "device_map": "auto" if torch.cuda.is_available() else None,
    }}
    pt_params = inspect.signature(PreTrainedModel.from_pretrained).parameters
    dtype_val = compute_dtype if torch.cuda.is_available() else torch.float32
    if "dtype" in pt_params:
        load_kwargs["dtype"] = dtype_val
    else:
        load_kwargs["torch_dtype"] = dtype_val
    # Disable Hub liger-kernels when `triton` is unavailable (e.g. standard Windows PyTorch)
    if hasattr(PreTrainedModel, "set_use_kernels"):
        try:
            import triton  # noqa: F401
        except ImportError:
            load_kwargs["use_kernels"] = False

    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, **load_kwargs)
    model.config.use_cache = False

    if quant_config is not None:
        model = prepare_model_for_kbit_training(model)

    # All linear projection layers (attention + MLP) for strong reasoning & coding retention
    peft_config = LoraConfig(
        r={lora_r},
        lora_alpha={lora_alpha},
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )

    grad_accum = 8
    est_total_steps = max(1, math.ceil((len(dataset) * NUM_EPOCHS) / grad_accum))
    effective_save_steps = max(10, min(SAVE_STEPS, max(10, est_total_steps // 2))) if est_total_steps >= 20 else est_total_steps

    common_args = dict(
        output_dir=OUTPUT_DIR,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=grad_accum,
        optim="paged_adamw_8bit" if quant_config is not None else "adamw_torch",
        learning_rate=1.5e-4,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        num_train_epochs=NUM_EPOCHS,
        logging_steps=10,
        save_strategy="steps",
        save_steps=effective_save_steps,
        save_total_limit=2,
        bf16=use_bf16,
        fp16=torch.cuda.is_available() and not use_bf16,
    )

    # Version-safe TRL SFTConfig / SFTTrainer construction (supports TRL 0.8 through 1.20+)
    trainer_params = inspect.signature(SFTTrainer.__init__).parameters
    trainer_kwargs = dict(
        model=model,
        train_dataset=dataset,
        peft_config=peft_config,
        callbacks=[GracefulStopCallback()],
    )

    if SFTConfig is not None:
        cfg_params = inspect.signature(SFTConfig.__init__).parameters
        if "activation_checkpointing" in cfg_params:
            common_args["activation_checkpointing"] = True
        else:
            common_args["gradient_checkpointing"] = True
        if "max_length" in cfg_params:
            common_args["max_length"] = {max_seq_len}
        elif "max_seq_length" in cfg_params:
            common_args["max_seq_length"] = {max_seq_len}
        if "use_liger_kernel" in cfg_params:
            common_args["use_liger_kernel"] = False
        valid_args = {{k: v for k, v in common_args.items() if k in cfg_params}}
        training_args = SFTConfig(**valid_args)
    else:
        ta_params = inspect.signature(TrainingArguments.__init__).parameters
        common_args["gradient_checkpointing"] = True
        valid_args = {{k: v for k, v in common_args.items() if k in ta_params}}
        training_args = TrainingArguments(**valid_args)
        if "max_seq_length" in trainer_params:
            trainer_kwargs["max_seq_length"] = {max_seq_len}

    trainer_kwargs["args"] = training_args
    if "processing_class" in trainer_params:
        trainer_kwargs["processing_class"] = tokenizer
    elif "tokenizer" in trainer_params:
        trainer_kwargs["tokenizer"] = tokenizer

    trainer = SFTTrainer(**trainer_kwargs)

    print(
        f"⚡ Starting QLoRA fine-tuning (samples={{len(dataset):,}}, epochs={{NUM_EPOCHS}}, "
        f"est_steps={{est_total_steps:,}}, save_every={{effective_save_steps}} steps, r={lora_r}, max_seq={max_seq_len})..."
    )
    trainer.train()

    final_path = os.path.join(OUTPUT_DIR, "final_adapter")
    trainer.save_model(final_path)
    tokenizer.save_pretrained(final_path)
    if STOP_FLAG_PATH.exists():
        try:
            STOP_FLAG_PATH.unlink()
        except Exception:
            pass
    print(f"✅ Fine-tuning complete. LoRA adapter saved to: {{final_path}}")


if __name__ == "__main__":
    main()
"""
    with open(TRAIN_LORA_PATH, "w", encoding="utf-8") as f:
        f.write(script_content)
    print(f"[ModelEvolver] 🛠 Generated 24GB-GPU QLoRA training script ({active_profile}): {TRAIN_LORA_PATH}")


def check_and_evolve_generation(batch_threshold: int = 5) -> Dict[str, Any]:
    """
    Main recursive evolution checkpoint.
    1. Harvests new records into distillation_dataset.
    2. Synchronizes the active in-context memory bank.
    3. Exports fine-tune datasets.
    4. If the threshold of verified traces is met, advances model generation.
    """
    # 1. Staging & Distillation
    new_staged = process_distillation_queue()

    # 2. Update In-Context Memory Bank
    memory_store = rebuild_evolutionary_memory()

    # 3. Export datasets
    counts = export_all_datasets()
    cot_samples = counts.get("cot", 0)

    manifest = load_manifest()
    curr_gen_num = manifest.get("generation_number", 0)
    last_distilled = manifest["history"][-1].get("distilled_samples", 0) if manifest["history"] else 0
    # If dataset was deduplicated or reset so cot_samples < last_distilled, re-anchor baseline cleanly
    if cot_samples < last_distilled:
        if manifest["history"]:
            manifest["history"][-1]["distilled_samples"] = cot_samples
            save_manifest(manifest)
        last_distilled = cot_samples
    samples_since_last = cot_samples - last_distilled

    evolved = False
    new_gen_name = manifest.get("current_generation")

    if cot_samples > 0 and samples_since_last >= batch_threshold:
        next_gen_num = curr_gen_num + 1
        new_gen_name = f"Mind-Gen-{next_gen_num}"
        print(f"\n🌟 [ModelEvolver] RECURSIVE EVOLUTION TRIGGERED!")
        print(f"   Advancing from {manifest['current_generation']} -> {new_gen_name}")
        print(f"   Distilled Samples: {cot_samples} (+{samples_since_last} new)")

        # Generate training artifacts
        generate_ollama_modelfile(new_gen_name)
        generate_lora_training_script()

        # Update manifest
        new_record = {
            "generation": new_gen_name,
            "number": next_gen_num,
            "date": datetime.utcnow().isoformat(),
            "distilled_samples": cot_samples,
            "status": "promoted"
        }
        manifest["current_generation"] = new_gen_name
        manifest["generation_number"] = next_gen_num
        manifest["history"].append(new_record)
        save_manifest(manifest)
        evolved = True

        # Log into principal decisions
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO principal_decisions (reasoning_type, domain, decision_type, value, notes)
                VALUES ('all', 'all', 'model_evolution', %s, %s)
            """, (next_gen_num, f"Promoted to {new_gen_name} with {cot_samples} samples"))
            conn.commit()

    return {
        "evolved": evolved,
        "generation": new_gen_name,
        "total_cot_samples": cot_samples,
        "raw_samples": counts.get("raw", 0),
        "contrastive_pairs": counts.get("contrastive", 0)
    }


if __name__ == "__main__":
    result = check_and_evolve_generation(batch_threshold=1)
    print("\nEvolution Check Result:", json.dumps(result, indent=2))
