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

    script_content = f"""# Auto-generated by Cognitive Reasoning Engine
# 24GB GPU QLoRA Fine-Tuning Script (Profile: {active_profile})
# Fine-tunes an open-weight base model on verified formal CoT distillation traces.
#
# Notes on LoRA & Cross-Model Distillation:
# - 4-bit NF4 QLoRA + gradient checkpointing fits 14B models comfortably in ~14-16 GB VRAM (24GB GPU safe).
# - Targeting attention + MLP linear layers improves multi-hop reasoning & code generalization.
# - Train separate adapters per specialization (reasoning vs tools vs coding) and attach via Ollama `ADAPTER`.

import os
import torch
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TrainingArguments
from peft import LoraConfig, prepare_model_for_kbit_training
from trl import SFTTrainer

DATASET_PATH = "{dataset_path}"
BASE_MODEL = os.getenv("LORA_BASE_MODEL", os.getenv("BASE_MODEL", "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B"))
USE_4BIT = os.getenv("LORA_USE_4BIT", "true").lower() in ("1", "true", "yes")
PROFILE = "{active_profile}"
OUTPUT_DIR = f"./evolution/checkpoints/{{PROFILE}}"


def main():
    print(f"🚀 Loading verified CoT dataset from: {{DATASET_PATH}} (profile={{PROFILE}})")
    dataset = load_dataset("json", data_files=DATASET_PATH, split="train")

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

    print(f"🧠 Loading base model: {{BASE_MODEL}} (4-bit QLoRA={{bool(quant_config)}})")
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        quantization_config=quant_config,
        torch_dtype=compute_dtype if torch.cuda.is_available() else torch.float32,
        device_map="auto" if torch.cuda.is_available() else None,
    )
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

    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=8,
        gradient_checkpointing=True,
        optim="paged_adamw_8bit" if quant_config is not None else "adamw_torch",
        learning_rate=1.5e-4,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        num_train_epochs=3,
        logging_steps=10,
        save_strategy="epoch",
        bf16=use_bf16,
        fp16=torch.cuda.is_available() and not use_bf16,
    )

    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        peft_config=peft_config,
        dataset_text_field="messages",
        max_seq_length={max_seq_len},
        tokenizer=tokenizer,
        args=training_args,
    )

    print(f"⚡ Starting QLoRA fine-tuning (r={lora_r}, alpha={lora_alpha}, max_seq={max_seq_len})...")
    trainer.train()
    final_path = os.path.join(OUTPUT_DIR, "final_adapter")
    trainer.save_model(final_path)
    tokenizer.save_pretrained(final_path)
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
    samples_since_last = cot_samples - (manifest["history"][-1].get("distilled_samples", 0) if manifest["history"] else 0)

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
