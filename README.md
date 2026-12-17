# 🧠 Cognitive Reasoning Engine

> *A recursive, self-evolving neuro-symbolic cognitive architecture that synthesizes its own curriculum, verifies formal logical derivations, governs difficulty homeostatically, and distills verified reasoning chains into local LLMs.*

Created by **David Grooms** ([MindxCorp](https://github.com/MindxCorp)) · [![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](./LICENSE)

---

## I. Core Philosophy: The Engine as a Evolving Cognitive System

Rather than treating an LLM as a static text predictor, the **Cognitive Reasoning Engine** runs a closed, continuous cognitive feedback loop that grows a structured reasoning *"Mind"* by:

1. **Synthesizing its own curriculum** across 12 formal reasoning modalities and multiple knowledge domains.
2. **Enforcing formal Chain-of-Thought (CoT)** derivations (`[FORMAL REASONING: <TYPE>]`) tailored to the specific logic framework required by each inquiry.
3. **Verifying proofs deterministically** (via SymPy SAT validity checks, sandboxed triplet execution, and an LLM-as-a-Judge fallback) with multi-attempt self-correction.
4. **Governing difficulty cybernetically** through an automatic **85% Homeostat Governor** that escalates complexity when mastery exceeds 90% and scaffolds when accuracy drops below 80%.
5. **Recursively distilling knowledge** into an active in-context exemplar memory bank, SFT/DPO fine-tuning datasets, LoRA training scripts, and a local Ollama reasoning model (**`mind-reasoner`**).

---

## II. Cognitive Agent Architecture

The engine is driven by a **6-agent primary cognitive pipeline** orchestrated by `cycle_manager.py`, supported by **4 specialized auxiliary agents**.

```mermaid
flowchart LR
    T["🧑‍🏫 Teacher Agent<br/>Curriculum & Synthesis"] --> S["👨‍🎓 Student Agent<br/>Formal CoT Derivation"]
    S --> V["🧪 Tester Agent<br/>SAT / Triplet / Judge"]
    V -- "Fail (Retry < 3)<br/>Targeted Hint" --> S
    V -- "Pass or Retry Limit" --> R["🪞 Reflective Agent<br/>Complexity & Tool Audit"]
    R --> P["🧭 Planner Agent<br/>85% Homeostat Governor"]
    P --> PR["🏛️ Principal Agent<br/>Safety Ceilings & Evolution"]
    PR -- "Next Cycle" --> T
```

### Primary 6-Agent Cognitive Loop

| Agent | Module | Role & Responsibilities |
| :--- | :--- | :--- |
| **Teacher Agent** | `agents/teacher_agent.py` + `agents/curriculum_selector.py` | Selects the next `(reasoning_type, domain)` focus using `select_curriculum_focus()` (prioritizing struggling `<80%` modalities for scaffolding and mastering `>90%` modalities for escalation). Generates domain-grounded tasks across 12 modalities from `tasks/curriculum_banks.py` and `tasks/logic_rules.py`, dynamically injecting multi-hop chains, secondary constraints, and distractor premises at complexity `>= 4`. |
| **Student Agent** | `agents/student_agent.py` | Prepares task context by injecting synthetic examples (`utils/example_injector.py`), evolved high-complexity in-context exemplars (`memory/evolutionary_memory.py`), and targeted retry hints (`utils/get_last_hint.py`). Queries the configured LLM via `llm/mind_interface.py` using method-specific formal CoT prompts (`llm/llm_utils.py`) and logs structured derivations and attempts. |
| **Tester Agent** | `agents/tester_agent.py` | Evaluates the student's output and reasoning path using deterministic verifiers (`utils/test_logic.py`, SymPy SAT `tools/symbolic_verifier.py`, sandboxed `executor/triplet_executor.py`) with an LLM-as-a-Judge semantic fallback (`llm/reasoning_judge.py`). On failure, generates diagnostic hints, logs evaluation reflections, and routes back to `student_agent` for up to 3 self-correction retries—generating contrastive recovery traces. |
| **Reflective Agent** | `agents/reflective_agent.py` | Audits recent tool test logs (`logs/tool_tests`), automatically disables unreliable tools (`<50%` success), detects sharp accuracy drop-offs (`>25%`) across complexity tiers (`analyze_complexity_trends`), writes structured records to `reflection_log`, and reinforces or deactivates reasoning types based on longitudinal empirical accuracy (`reflective_evolution`). |
| **Planner Agent** | `agents/planner_agent.py` | Executes the **Cybernetic 85% Homeostat Governor** (`run_85_percent_homeostat`), dynamically calibrating `curriculum_targets` and `complexity_targets` per `(reasoning_type, domain)` to maintain the optimal ~85% learning gradient. Also detects recent failure/success clusters and queues mutation evaluation or tool maintenance tasks in `agent_tasks`. |
| **Principal Agent** | `agents/principal_agent.py` | Enforces executive safety ceilings by lowering `max_cx` in `complexity_targets` when `reflective_agent` flags accuracy cliffs (`lower_max_complexity`), logging decisions to `principal_decisions`. At cycle completion (`cycle_manager.py`), invokes `evolution/model_evolver.py` to stage distillation traces, rebuild in-context memory, export JSONL datasets, and promote model generations (`Mind-Gen-0` → `Mind-Gen-N`). |

### Auxiliary & Specialized Agents

| Agent | Module | Role & Responsibilities |
| :--- | :--- | :--- |
| **Curriculum Selector** | `agents/curriculum_selector.py` | Queries empirical `student_attempts` accuracy to steer the Teacher Agent toward Frustration Zone (`<80%`) remediation or Comfort Zone (`>90%`) complexity escalation. |
| **Meta Agent** | `agents/meta_agent.py` | Identifies underperforming reasoning types from `task_performance` and synthesizes mutated hybrid reasoning subtypes into `reasoning_types` and `reasoning_evolution`. |
| **Assistant Agent** | `agents/assistant_agent.py` | Autonomous tool-engineering agent that consumes pending `agent_tasks` (created by `planner_agent`) to generate or repair Python tool modules under `tools/`. |
| **Tool Tester Agent** | `agents/tool_tester_agent.py` | Runs automated regression and health checks across active tools in `tool_registry` and writes timestamped JSON results to `logs/tool_tests` for the Reflective Agent. |
| **Question Builder Agent** | `agents/question_builder_agent.py` | Template-driven semantic task builder that injects domain-specific concepts into structured reasoning templates. |

---

## III. Supported Reasoning Modalities (12 Frameworks)

Every task and interactive chat inquiry is structured around a formal derivation template (`[FORMAL REASONING: <TYPE>]`):

| Modality | Formal Method & Verification Focus |
| :--- | :--- |
| **`symbolic_logic`** | Propositional/predicate formalization (`P -> Q`), Modus Ponens/Tollens, fallacy detection, SymPy SAT UNSAT truth verification (`VALID` / `INVALID`). |
| **`deduction`** | Major premise (universal law), minor premise (instantiation), formal inference rule, necessary conclusion. |
| **`abduction`** | Unexplained observation, background constraints, competing hypotheses, Occam's razor parsimony selection. |
| **`induction`** | Base sequence/empirical cases, recursive invariant extraction, universal generalization. |
| **`causal_induction`** | Empirical observations, Mill's Methods (Agreement/Difference), causal mechanism vs. spurious correlation. |
| **`counterfactual`** | Factual base (`X=x, Y=y`), causal graph (`X -> M -> Y`), Pearl's `do(X=x')` intervention, invariant background, alternate trajectory `Y'`. |
| **`analogical`** | Base domain relation `R(A, B)`, target structure, relational isomorphism (`f: Base -> Target`), projected inference. |
| **`contrastive`** | Fact `P` vs. Foil `Q`, shared baseline, differentiating causal factor (`Delta`), explanatory divergence. |
| **`teleological`** | System telos (goal), structural mechanism, means-end analysis, functional purpose. |
| **`teleo-abduction`** | Hybrid evolutionary/adaptive inference: environmental pressure, teleological constraint, candidate adaptations, optimal means-end selection. |
| **`fuzzy_deduction`** | Soft evidence degrees, confidence-weighted rules, evidential aggregation, defuzzified conclusion. |
| **`philosophical_deduction`** | Foundational ethical/philosophical axioms, conceptual boundaries, dialectical non-contradiction, verdict. |

---

## IV. Cybernetic 85% Homeostat Governor

If accuracy sits at 100%, the engine produces zero failures to reflect upon and zero contrastive pairs (`fail → hint → pass`) for DPO/RLHF distillation. Inspired by cybernetic control theory and the *85% Rule for Optimal Learning*, `planner_agent.run_85_percent_homeostat()` continuously regulates difficulty per `(reasoning_type, domain)`:

- **Comfort Zone (`Accuracy > 90%`)**: Escalates complexity (`C_max = min(10, C_max + 1)`), triggering multi-hop chains, constraints, and distractor premises in `tasks/curriculum_banks.py`.
- **Optimal Flow Channel (`80% <= Accuracy <= 90%`)**: Maintains current difficulty band for maximum learning gradient and rich contrastive distillation pairs.
- **Frustration Zone (`Accuracy < 80%`)**: Scaffolds by lowering `C_max = max(1, C_max - 1)` to stabilize foundational reasoning.

---

## V. Selectable Training AI LLM, Model Specialization & LoRA Considerations

The engine decouples the **Student Solver LLM** (the model being trained/evaluated) from the **Training AI LLM** (which synthesizes fresh curriculum questions in `teacher_agent.py` and grades/coaches answers in `reasoning_judge.py`), plus an optional **Coding LLM** override for `assistant_agent.py`.

### 1. Multi-Provider Support & Automatic Safe Fallback
Configure providers either in `.env` or live from the Mission Control **🧠 LLM** modal:
- **Local Ollama (Default):** `deepseek-r1:14b` (zero external cost, private, 24GB GPU friendly).
- **OpenAI:** `gpt-4o`, `gpt-4o-mini`, `o3-mini`, `o1` (requires `OPENAI_API_KEY` in `.env`; automatically handles o-series parameter rules).
- **Anthropic Claude:** `claude-3-7-sonnet-20250219`, `claude-3-5-sonnet-20241022`, `claude-3-5-haiku-20241022` (requires `ANTHROPIC_API_KEY` in `.env`).
- **Custom OpenAI-Compatible:** DeepSeek API, Groq, OpenRouter, vLLM, LM Studio (`CUSTOM_BASE_URL`, `CUSTOM_MODEL`, `CUSTOM_API_KEY`).
- **Fallback Guarantee:** If a cloud provider is selected without its credentials in `.env` (or is unreachable at runtime), the router in `llm/mind_interface.py` **automatically falls back to local Ollama `deepseek-r1:14b`**.

### 2. Model Specialization Strategy (Reasoning vs. Tools vs. Coding)
Different agents benefit from different model families:

| Workload / Agent Role | Optimal Model Class | Recommended Models |
| :--- | :--- | :--- |
| **Student Solver (`student`) & Judge (`reasoning_judge`)** | **Reasoning LLMs** — deep multi-step deduction, fallacy checking, counterfactual do-calculus | Local: `deepseek-r1:14b`, `qwq:32b`; Cloud: `o3-mini`, `o1`, `claude-3-7-sonnet`, `deepseek-reasoner` |
| **Teacher Question Synthesis (`teacher`)** | **Tools / Structured Instruction LLMs** — creative domain diversity with strict JSON schema adherence | Local: `deepseek-r1:14b`, `qwen2.5:14b`; Cloud: `gpt-4o`, `claude-3-5-sonnet` |
| **Assistant Tool Engineer (`assistant`)** | **Coding LLMs** — clean Python syntax, SymPy/AST verifier maintenance | Local: `qwen2.5-coder:7b-instruct`, `codellama`; Cloud: `claude-3-7-sonnet`, `gpt-4o` |

> Note: `symbolic_logic` tasks always remain mathematically grounded in `tasks/logic_rules.py` + SymPy SAT (`tools/symbolic_verifier.py`) so truth-table validity never hallucinates, even when `TRAINING_QUESTION_MODE=llm`.

### 3. Recursive Model Evolution & 24GB GPU QLoRA Considerations
At the end of each cognitive cycle, `evolution/model_evolver.py` runs:

1. **Harvesting (`distillation_builder.py`)**: Stages verified attempts, hints, and reflections into `distillation_dataset`.
2. **In-Context Memory (`memory/evolutionary_memory.py`)**: Indexes top-complexity verified proofs into `memory/evolutionary_exemplars.json`, dynamically feeding gold exemplars back into future Student prompts.
3. **Dataset Export (`export_distillation_dataset.py`)**:
   - `datasets/fine_tune_cot.jsonl` — Chat-formatted verified CoT traces tagged with `student_*` and `training_*` provenance metadata for SFT / QLoRA.
   - `datasets/contrastive_distillation.jsonl` — Self-correction pairs (`initial_error → hint_received → corrected_reasoning`) for DPO / RLHF.
   - `datasets/distillation_dataset.jsonl` — Full raw trace corpus.
4. **24GB GPU QLoRA & Adapter Architecture (`evolution/train_lora.py`)**:
   - **VRAM Budget (4-bit NF4 QLoRA):** Standard fp16 LoRA on a 14B model requires ~28 GB+ VRAM (OOM on 24GB cards). The generated `train_lora.py` uses **4-bit NF4 QLoRA + `bf16` compute + gradient checkpointing + `paged_adamw_8bit`**, fitting a 14B base model (`deepseek-ai/DeepSeek-R1-Distill-Qwen-14B`) comfortably inside **~14–16 GB VRAM**.
   - **Target Modules & Rank by Profile (`LORA_PROFILE`):** Targets all attention + MLP linear layers (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`). Uses `r=32, alpha=64, max_seq_length=2048` for `reasoning` and `coding` profiles (preserving long multi-hop proofs), and `r=16, alpha=32, max_seq_length=1536` for `tools` profiles.
   - **Modular Adapters (Avoid Catastrophic Forgetting):** Train separate LoRA adapters per specialization (`checkpoints/reasoning/`, `checkpoints/tools/`, `checkpoints/coding/`) on the same base model and attach them cleanly via Ollama's `ADAPTER` directive in `evolution/Modelfile`.
   - **Distillation Licensing Note:** When fine-tuning weights (LoRA) on synthetic outputs, review your cloud provider's Terms of Service if using commercial APIs as the Training AI; using local open-weight teachers (e.g., `deepseek-r1:14b`, `qwen2.5:14b`, `llama3.3`) avoids closed-API distillation restrictions.

#### Dataset Size vs. Resulting Model Size per Number of Q&A Interactions
Each completed **Teacher → Student → Tester → Reflective → Planner → Principal** cycle produces one verified interaction; passing cycles append **1 unique Chain-of-Thought (CoT) trace** (~1.8 KB on average, deduplicated by `(task_id, attempt_number)` and prompt/completion signature) to `datasets/fine_tune_cot.jsonl`.

> **Important:** The **resulting model size does NOT grow** with the number of training traces. LoRA adapter size is fixed by the model architecture and rank (`r`), and merged GGUF size is fixed by the base parameter count (e.g. 14B) and quantization level (`Q4_K_M`, `Q5_K_M`, `Q8_0`). More unique traces change **dataset disk size**, **training time**, and **reasoning breadth/quality** — not the final weight file size.

| Unique Q&A Traces (`fine_tune_cot.jsonl`) | `fine_tune_cot.jsonl` Size | Optimizer Steps (`eff. batch 8`, 1 epoch) | Est. QLoRA Train Time (24GB GPU, ~7.5s/step) | LoRA Adapter Size (`r=32` / `r=16`) | Merged 14B GGUF Size (`Q4_K_M` / `Q5_K_M` / `Q8_0`) | Practical Use Case |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **500** | ~0.9 MB | ~63 steps | ~8–10 min | ~275 MB / ~138 MB | ~9.0 GB / ~10.5 GB / ~15.5 GB | Fast smoke test & CoT formatting alignment |
| **1,000** | ~1.8 MB | ~125 steps | ~16 min | ~275 MB / ~138 MB | ~9.0 GB / ~10.5 GB / ~15.5 GB | Lightweight specialization on 2–4 modalities |
| **2,500** | ~4.4 MB | ~313 steps | ~40 min | ~275 MB / ~138 MB | ~9.0 GB / ~10.5 GB / ~15.5 GB | **Recommended sweet spot** for balanced 12-modality QLoRA |
| **5,000** | ~8.8 MB | ~625 steps | ~1.3 hrs | ~275 MB / ~138 MB | ~9.0 GB / ~10.5 GB / ~15.5 GB | Strong multi-domain coverage & deeper complexity bands |
| **10,000** | ~17.6 MB | ~1,250 steps | ~2.6 hrs | ~275 MB / ~138 MB | ~9.0 GB / ~10.5 GB / ~15.5 GB | Extended high-diversity corpus (best built in batches) |

- **Controlling Loop Run Length (`🎯 Cycles` Auto-Stop):** On **Mission Control**, set the **🎯 Cycles** box next to **Start Loop** (or `Target Q&A Interactions` in **⚙️ Tweaks**) before clicking **Start Loop** — e.g. `500` or `1000` — to automatically pause the loop once that many full Q&A cycles complete (`0` = unlimited). Because real 14B LLM cycles take ~15–20 seconds each, running in targeted batches of 500–1,000 cycles lets you verify modality balance before launching QLoRA training.
- **Safe QLoRA Training Controls:** Inside **📦 Export Model → Quick Setup & Training Shortcuts**, you can cap the unique sample budget (`LORA_MAX_SAMPLES`, default `3000`), set `LORA_EPOCHS` (default `1`), save periodic step checkpoints (`LORA_SAVE_STEPS`, default `100`), and click **⏹️ Save & Stop** at any time to cleanly persist `final_adapter` without losing progress.

### Local Ollama Model (`mind-reasoner:latest`) for 24GB GPUs
This repository ships with **no pre-baked dev datasets or model weights** so you start from a clean `Mind-Gen-0` baseline and grow your own datasets and models locally. To bootstrap the starter 14B Ollama profile on a 24GB GPU (~9.0 GB VRAM in Q4 quantization, leaving ~15 GB headroom for 32K context):

```bash
ollama pull deepseek-r1:14b
ollama create mind-reasoner -f ./evolution/Modelfile.example
```

As your engine runs cycles locally, `evolution/model_evolver.py` will automatically generate your own `datasets/*.jsonl`, `memory/evolutionary_exemplars.json`, `evolution/Modelfile`, and `evolution/train_lora.py` (all gitignored).

### 4. Exporting & Publishing Evolved Models (Ollama / Hugging Face / GGUF)
Once you have evolved generations (and optionally trained a LoRA adapter via `python evolution/train_lora.py`), use the **📦 Export Model** popup on **Mission Control** (`http://127.0.0.1:3080`) or run `evolution/export_model.py` directly from the CLI to build a transferable bundle inside `evolution/exports/<export_name>/` (gitignored).

#### Export Modes
| Mode | What It Does | Requirements |
| :--- | :--- | :--- |
| **`bundle`** *(Default)* | Aligns `evolution/Modelfile` with `evolution/checkpoints/<profile>/final_adapter`, copies any trained LoRA adapter, and generates a ready-to-push folder containing `Modelfile`, Hugging Face Model Card (`README.md` with YAML frontmatter), `export_manifest.json`, `push_to_hub.py`, and `publish_commands.ps1` / `.sh`. | None — works immediately without GPU or `llama.cpp`. |
| **`merge_only`** | Merges your trained PEFT LoRA weights into the Hugging Face base model (`merge_and_unload()`) into `merged_hf/` alongside the Ollama/HF bundle files. | Trained LoRA checkpoint + `torch`, `transformers`, `peft`. |
| **`full_gguf`** | Merges LoRA → converts to F16 GGUF via `llama.cpp` (`convert_hf_to_gguf.py`) → quantizes via `llama-quantize` → writes a standalone `FROM ./<model>-<quant>.gguf` `Modelfile` and Hugging Face Model Card. | Trained LoRA checkpoint + `torch`/`transformers`/`peft` + `llama.cpp` (`LLAMA_CPP_DIR` or PATH). |

#### Configurable Export Options (Mission Control Popup & CLI)
- **Specialization Profile & Adapter Path**: Choose `reasoning`, `tools`, or `coding` (or pick any auto-detected checkpoint under `evolution/checkpoints/`). Automatically fixes the `ADAPTER` directive in `evolution/Modelfile`.
- **Quantization & Runtime Parameters**: Select GGUF quantization (`Q4_K_M`, `Q5_K_M`, `Q6_K`, `Q8_0`, `F16`), optional `llama.cpp` path, keep/discard intermediate F16 GGUF, `temperature`, `num_ctx`, and Model Card `license`.
- **Quick Setup & Training Shortcuts (Export Popup)**: When ML/PEFT packages, `llama.cpp`, or a trained LoRA adapter are missing, the popup provides 1-click buttons to install `requirements-evolution.txt` (with optional PyTorch CUDA `cu124`), download pre-built `llama.cpp` GGUF tools into `evolution/llama.cpp/` (no C++ build needed), or run `evolution/train_lora.py` with live terminal logs and cancel support.
- **Publishing Targets & Conditional Pre-Flight Checks**: Optionally run `ollama create <tag>`, `ollama push <tag>`, include `fine_tune_cot.jsonl`, or upload directly to Hugging Face Hub (`hf_repo_id`, public or private, using `HF_API_TOKEN` / `HF_TOKEN` from `.env`). Checking a publishing target reveals live pre-flight checks (namespaced Ollama tag, `~/.ollama/id_ed25519` keypair, HF Repo ID, inline `HF_API_TOKEN` saver, and **🔍 Verify Credentials**).
- **Distribution Note**: Multi-GB `.safetensors` and `.gguf` weights are gitignored and should be hosted on **Hugging Face Hub** (runnable directly in Ollama via `ollama run hf.co/<user>/<repo>:Q4_K_M`) or the **Ollama Registry** (`ollama push`), rather than pushed to GitHub git history.

#### Export CLI & API Examples
```bash
# Install QLoRA / LoRA merge / GGUF export dependencies (24GB NVIDIA GPU):
pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements-evolution.txt

# Inspect environment readiness (trained adapters, PyTorch/PEFT, llama.cpp, Ollama CLI, HF token):
python evolution/export_model.py --inspect

# Build a ready-to-push Ollama + Hugging Face bundle immediately:
python evolution/export_model.py --mode bundle --profile reasoning --ollama-tag mind-reasoner:latest

# Full standalone GGUF pipeline (after running `python evolution/train_lora.py`):
python evolution/export_model.py --mode full_gguf --profile reasoning --quant Q4_K_M --ollama-create --hf-repo-id MindxCorp/mind-reasoner-14b-gguf
```
API endpoints exposed by `web/server.py`: `GET /api/evolution/export/info`, `POST /api/evolution/export/run`, `GET /api/evolution/export/status/{job_id}`, `POST /api/evolution/export/verify-credentials`, `POST /api/evolution/export/save-hf-token`, `POST /api/evolution/setup/run`, `GET /api/evolution/setup/status/{job_id}`, and `POST /api/evolution/setup/cancel/{job_id}`.

---

## VI. Web Interfaces: Mission Control, Cognitive Chat & Premise Factory

The FastAPI + Uvicorn server (`web/server.py`) serves three interconnected web interfaces on **`http://127.0.0.1:3080`** with **dual client + server UI state persistence** (`localStorage` + `/api/ui-state/*`) and no-cache headers—so navigating freely between Mission Control, Cognitive Chat, and Premise Factory keeps your previous inputs, conversations, and extracted results intact until you explicitly click **Reset**.

### 1. Mission Control Dashboard (`http://127.0.0.1:3080`)
- **Live Loop Controls**: Inline **🎯 Cycles** auto-stop limit (`0` = unlimited, auto-pauses cleanly once `N` completed Q&A cycles finish), `Start Loop`, `Pause`, `Step Once`, `Reset Cycle`, **`Reset Metrics`** (lightweight telemetry reset keeping datasets & LoRAs), and **`🧨 Wipe All Data & LoRAs`** (warning-guarded full factory wipe that removes all collected DB traces, distilled JSONLs, evolutionary memory, trained LoRA checkpoints, and optional export bundles back to `Mind-Gen-0` while preserving `.env`, `evolution/llama.cpp/`, and core configuration).
- **6-Agent Pipeline Visualizer**: Real-time highlight of the active agent in the cognitive loop.
- **Agent Dialogue Stream & Verification Inspector**: Inspect live premises, SymPy SAT proofs, hints, reflections, and homeostat adjustments.
- **Scorecard & Model Evolution Panel**: Live accuracy, attempt counts, per-modality / per-domain breakdowns, active tools, generation progress, and a one-click **📦 Export Model** popup (also available in the top toolbar) for packaging Ollama / Hugging Face / GGUF bundles with live progress logs and copyable publish commands.
- **Multi-Provider LLM Switcher & Tweaks Modal**: Switch live between **Simulated (SymPy Offline)**, **Ollama (Local/Remote)**, **OpenAI**, **Anthropic Claude**, and **Custom OpenAI-Compatible** endpoints, plus adjust step interval, retries, complexity bounds, and active domains.

### 2. Interactive Cognitive Chat (`http://127.0.0.1:3080/chat`)
Powered by `llm/chat_solver.py`, `/api/chat/context`, and `/api/chat/solve`:
- **Two-Tier Learning-Loop Enhancement:**
  1. **Immediate In-Context Evolved Memory (Before LoRA Training):** Automatically retrieves up to 2 top verified, high-complexity gold proofs for the detected modality/domain from `memory/evolutionary_exemplars.json` and injects them into the Chat prompt (toggleable via **🧬 Inject Live Evolved Memory** in the sidebar). Every response displays a live provenance badge (`🧬 +2 Evolved Exemplars (Mind-Gen-X)`) so Chat benefits from your learning loops immediately without waiting for weight fine-tuning.
  2. **Permanent Weight Enhancement (After LoRA Training & Ollama Registration):** Includes a live **Ollama Model Selector** in the sidebar (auto-populated from your local Ollama server via `/api/chat/context`) and a header status pill distinguishing **⭐ Evolved** (`mind-reasoner:latest` or custom exported tags) from **Base** (`deepseek-r1:14b`) models. Once you train a LoRA and export/register your model in Ollama (e.g., via Mission Control's **📦 Export Model → Register in local Ollama** or `ollama create mind-reasoner:latest -f ./Modelfile`), select it in the Chat sidebar—or let Chat auto-select `mind-reasoner:latest`—to run inference directly on your evolved weights.
- **Epistemic Auto-Detection**: Analyzes natural-language problems and automatically selects the appropriate reasoning modality (or allows manual override across all frameworks).
- **3-Tier Structured Output**:
  1. **Modality & Rationale Banner** (with model & evolved-memory provenance badges) explaining why the framework was selected.
  2. **Expandable `<think>` Deliberation Trace** showing internal reasoning.
  3. **Numbered `[FORMAL REASONING: <TYPE>]` Derivation** + highlighted **Verified Conclusion**.
- **Premise Factory Integration & Persistent History**: Includes **🏭 Go to Premise Factory** navigation buttons (header + sidebar), automatically hydrates premises sent from Premise Factory with `symbolic_logic` pre-selected, preserves conversation history, selected Ollama model, and memory toggle across page switches, and provides a **🔄 Reset Chat** button to start fresh.
- **1-Click Test Scenarios** for Counterfactuals, Diagnostic Abduction, Symbolic Logic, Teleo-Abduction, and Ethical Deduction.

### 3. Premise Factory (`http://127.0.0.1:3080/premise-factory`)
A **Copi Symbolic Logic workbench** (`premise_factory/`) that converts raw prose, documents, or web articles into canonical logical premises, algebraic Copi/AST symbolic forms, $2^n$ truth tables, and automated 19-rule natural deduction proofs.

#### Multi-Source Context-Preserving Input (Layer 1)
- **📝 Text Input**: Paste paragraphs, essays, legal/scientific arguments, or syllogisms (with 1-click presets for Socrates, Multi-Argument Chains, Copi 19-Rule Proofs, and Invalid Fallacies).
- **📄 File Upload**: Drag-and-drop or browse `.pdf`, `.docx`, `.txt`, `.md`, `.html`, `.rtf`, `.json`, or `.csv` files (up to 12 MB). Preserves headings, sections, paragraphs, lists, quotes, and tables using BeautifulSoup4 + `lxml`, `python-docx` (with built-in OOXML fallback), and a prioritized PDF cascade (`PyMuPDF` → `pdfplumber` → `pypdf` → built-in stream fallback).
- **🌐 URL Fetch**: Fetches remote web pages or documents, strips boilerplate navigation/scripts, and preserves document hierarchy.

#### Multi-Layer Extraction & Consistent Entity Registry (Layer 2)
- Strips rhetorical hedging/filler and simplifies statements into clean simple or compound logical English:
  > *Input:* `"As far as we know, every human is mortal. We know that Socrates is a human. And so, Socrates is definitely mortal."`  
  > *Premises Output:* `All humans are mortals.` / `Socrates is human.` / `Therefore, Socrates is mortal.`
- Maintains **one consistent document-wide Entity & Symbol Registry** (predicates like `H(x)`, `M(x)`, constants like `s`, and propositional variables `P`, `Q`, `R`, …) so identical entities and propositions always map to the exact same symbol across multiple sub-arguments and chained final conclusions.
- Supports three selectable extraction engines: **Deterministic Copi Rules (Instant/Offline)**, **Auto (LLM + Copi AST Verification)**, and **LLM Deep Extraction**.

#### Two Primary Outputs & Chat Handoff
1. **Output 1 — Logical Premises (Simplified Text)**: Editable canonical premises and conclusions with **💬 Send Premises to Chat** and **📐 Send Premises + Symbols to Chat** buttons that open `/chat` pre-loaded with your premises while keeping Premise Factory's state intact when you return.
2. **Output 2 — Algebraic Symbols (Copi & AST)**: Synchronized views for **Combined**, **Copi (`~ • ∨ ⊃ ≡ (x) (∃x)`)**, **AST S-Expressions**, and **Normalized ASCII Tokens**, plus live entity-legend chips:

| Copi Symbol | Logical Meaning | Normalized ASCII Token | AST Node Format |
| :---: | :--- | :---: | :--- |
| `~` | Negation | `NOT` | `(NOT p)` |
| `•` | Conjunction | `AND` | `(AND p q)` |
| `∨` | Disjunction | `OR` | `(OR p q)` |
| `⊃` | Material Conditional | `IMP` | `(IMP p q)` |
| `≡` | Material Biconditional | `IFF` | `(IFF p q)` |
| `(x)` | Universal Quantifier | `FORALL` | `(FORALL x (P x))` |
| `(∃x)` | Existential Quantifier | `EXISTS` | `(EXISTS x (P x))` |

#### Copi Truth Tables, 19-Rule Proofs & Interactive Sandbox (Layer 3)
- **$2^n$ Truth Table Validity Tester**: Evaluates every truth-value combination per argument (and across end-to-end chained document conclusions), highlights **Critical / Premise Rows** (all premises True) and **Counterexample Rows** (all premises True, conclusion False), instantiates quantifiers over active domain constants, and cross-checks large formulas with SymPy SAT.
- **Automated Proof Engine & Interactive 19-Rule Sandbox**:
  - **Part A — Rules of Inference (Top-Level Forward-Chaining)**: `1. MP`, `2. MT`, `3. HS`, `4. DS`, `5. CD`, `6. DD` & `6b. Abs`, `7. Simp`, `8. Conj`, target-constrained `9. Add`, plus Universal Instantiation (`UI`).
  - **Part B — Rules of Replacement (Bidirectional Sub-Tree AST Rewrites)**: `10. DeM`, `11. Com`, `12. Assoc`, `13. Dist`, `14. DN`, `15. Trans`, `16. Impl`, `17. Equiv`, `18. Exp`, `19. Taut`.
- **Multi-Layer Pipeline Inspector & Reset**: Inspect Layer 1 document blocks, Layer 2 raw-to-simplified transformations, and Layer 3 argument dependency graphs, or click **🔄 Reset Page** to clear saved state.

#### Premise Factory API Endpoints
- `GET /premise-factory` — Serves the Premise Factory web UI.
- `POST /api/premise-factory/analyze` — Runs the 3-layer extraction pipeline on raw text or a URL.
- `POST /api/premise-factory/analyze-file` — Multipart file upload extraction and analysis.
- `POST /api/premise-factory/evaluate-symbolic` — Direct truth-table & 19-rule proof evaluation for custom Copi/AST formulas.
- `POST /api/premise-factory/apply-rule` — Interactive Part A inference stepper and Part B AST replacement rewriter.
- `GET /api/premise-factory/rules` — Returns the complete Copi symbol table and 19-rule reference catalog.
- `GET / POST / DELETE /api/ui-state/{chat|premise_factory|chat_handoff}` — Cross-page persistent UI session state.

---

## VII. Quick Start & Installation

### Prerequisites
- **Python 3.10+**
- **Ollama** (optional, recommended for local GPU inference with `deepseek-r1:14b` / `mind-reasoner`)
- **MySQL 8+** (optional — the engine automatically falls back to zero-config local **SQLite** when `USE_SQLITE=1` or MySQL is unreachable)

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/MindxCorp/reasoning-engine.git
cd reasoning-engine
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
# Optional — for complex/multi-column PDF and native .docx layout extraction in Premise Factory:
# pip install pypdf pymupdf python-docx
```

### 2. Configure Environment
Copy the template and edit your settings:
```bash
cp .env.example .env
```
- **Ready out of the box (Fully Dynamic Live LLM Mode):** `.env.example` defaults to `USE_SQLITE=1`, `LLM_PROVIDER=ollama`, `LLM_MODEL=deepseek-r1:14b`, `TRAINING_LLM_PROVIDER=ollama`, `TRAINING_QUESTION_MODE=llm`, and `SOLVER_MODE=api`—so after `ollama pull deepseek-r1:14b`, new users immediately generate original cross-domain questions across all 12 reasoning modalities and 8 subjects with zero simulated sessions.
- Never commit `.env` — it is ignored by `.gitignore`.

### 3. Build the Local Ollama Model (Optional, Recommended for 24GB GPU)
```bash
ollama pull deepseek-r1:14b
ollama create mind-reasoner -f ./evolution/Modelfile.example
```

### 4. Launch Mission Control, Cognitive Chat & Premise Factory
- **Windows (Batch):** `start_dashboard.bat`
- **Windows (PowerShell):** `.\start_dashboard.ps1`
- **Cross-Platform / Direct:**
  ```bash
  python web/server.py
  ```
Open:
- **Mission Control Dashboard:** `http://127.0.0.1:3080`
- **Cognitive Chat Interface:** `http://127.0.0.1:3080/chat`
- **Premise Factory Workbench:** `http://127.0.0.1:3080/premise-factory`

### 5. Headless CLI Execution & Verification Tests
```bash
# Execute a single cognitive step via the 6-agent state machine:
python cycle_manager.py

# Or inspect database metrics in the terminal:
python status_dashboard.py

# Run the Premise Factory & Copi Symbolic Logic test suite:
python premise_factory/test_premise_factory.py
```

---

## VIII. Repository Structure

```text
reasoning_engine/
├── agents/                     # Primary 6-agent loop + auxiliary agents
│   ├── teacher_agent.py        # Curriculum-guided task synthesis
│   ├── curriculum_selector.py  # Homeostatic focus selection (<80% / >90%)
│   ├── student_agent.py        # Formal CoT solver with exemplars & retry hints
│   ├── tester_agent.py         # Deterministic + LLM-Judge verification & retries
│   ├── reflective_agent.py     # Complexity cliff & tool reliability audits
│   ├── planner_agent.py        # 85% Homeostat Governor & task planning
│   ├── principal_agent.py      # Safety ceilings & executive decisions
│   ├── meta_agent.py           # Hybrid reasoning subtype mutation
│   ├── assistant_agent.py      # Autonomous tool repair/generation
│   ├── tool_tester_agent.py    # Automated tool health testing
│   └── question_builder_agent.py
├── tasks/                      # 12 reasoning generators + curriculum banks
│   ├── curriculum_banks.py     # Domain banks + dynamic complexity escalation
│   ├── logic_rules.py          # Symbolic logic generator (SymPy-grounded)
│   ├── hybrid/teleo_abduction.py
│   └── {deduction,abduction,induction,counterfactual,teleological,...}.py
├── llm/                        # Multi-provider LLM interface & chat solver
│   ├── mind_interface.py       # Simulated, Ollama, OpenAI, Custom endpoints
│   ├── llm_utils.py            # Formal CoT templates & prompt construction
│   ├── reasoning_judge.py      # Semantic verification judge fallback
│   └── chat_solver.py          # Epistemic classifier & interactive solver
├── tools/                      # Verifiers & cognitive tools
│   ├── symbolic_verifier.py    # SymPy SAT validity & counter-model prover
│   ├── dag_explorer.py         # Causal DAG traversal
│   ├── symbolic_planner.py     # Goal/constraint planner
│   └── sandbox_utils.py        # Safe AST/subprocess sandboxing
├── executor/
│   └── triplet_executor.py     # Safe program/input/output triplet evaluator
├── evolution/                  # Recursive model promotion, fine-tuning & export
│   ├── model_evolver.py        # Generation tracking & local artifact generator
│   ├── export_model.py         # LoRA merge, GGUF conversion & HF/Ollama bundle exporter
│   └── Modelfile.example       # Starter Ollama template (local models & exports gitignored)
├── memory/                     # Active in-context memory & evolution logs
│   ├── evolutionary_memory.py  # Gold exemplar indexing & retrieval
│   └── reasoning_evolution.py  # Symbolic longitudinal performance logger
├── db/
│   └── connect.py              # MySQL primary + automatic SQLite fallback
├── premise_factory/            # Premise Factory (Copi Symbolic Logic Workbench)
│   ├── text_extractor.py       # Layer 1: Context-preserving text, PDF/DOCX/HTML & URL extractor
│   ├── pipeline.py             # Layer 2: Premise simplification, entity registry & argument chaining
│   ├── copi_engine.py          # Layer 3: Copi AST parser, 19 Rules engine & 2^n truth tables
│   ├── router.py               # FastAPI router for /premise-factory & /api/premise-factory/*
│   ├── index.html              # Premise Factory UI workbench
│   ├── premise_factory.css     # Workbench styling (extends Mission Control theme)
│   ├── premise_factory.js      # Interactive client, Chat handoff & persistent UI state
│   └── test_premise_factory.py # Unit & FastAPI integration test suite
├── web/                        # Mission Control & Cognitive Chat UI
│   ├── server.py               # FastAPI + Uvicorn backend API & persistent UI state store
│   ├── index.html              # Mission Control dashboard
│   ├── chat.html               # Interactive Cognitive Chat UI (linked to Premise Factory)
│   ├── dashboard.js            # Live telemetry & modal controllers
│   └── style.css               # Mission Control dark theme
├── datasets/                   # Distillation scripts (JSONL outputs gitignored)
├── scripts/                    # Maintenance & DB registration utilities
├── utils/                      # State tracker/healer, complexity estimator, hints
├── cycle_manager.py            # 6-agent state machine orchestrator
├── distillation_builder.py     # Stages verified traces into distillation DB
├── export_distillation_dataset.py
├── .env.example                # Safe environment variable template
├── .gitignore                  # Excludes secrets, DBs, logs, large JSONLs
├── LICENSE                     # GNU Affero General Public License v3.0 (AGPL-3.0)
├── requirements.txt            # Core web, symbolic verification & LLM dependencies
└── requirements-evolution.txt  # Optional QLoRA training, LoRA merge & GGUF export stack
```

---

## IX. Contributing & Bug Fixes

Community contributions, bug reports, and reasoning framework suggestions are welcome!

1. **Report a Bug or Suggest a Feature**: Open an [Issue](https://github.com/MindxCorp/reasoning-engine/issues) describing the reproduction steps, modality, or proposed enhancement.
2. **Submit a Code Fix**:
   - Fork the repository (`MindxCorp/reasoning-engine`).
   - Create a feature/fix branch (`git checkout -b fix/your-change`).
   - Commit your changes cleanly (ensure `.env` and runtime data remain untracked).
   - Open a **Pull Request** describing what your change resolves.
   - *Note:* By submitting a Pull Request, you agree that your contribution may be distributed under both the **AGPL-3.0** license and any commercial license offered by **MindxCorp**.

---

## X. License & Commercial Licensing

**Copyright © 2025–2026 David Grooms (MindxCorp). All rights reserved.**

### Open-Source License (GNU AGPL-3.0)
This project is free and open-source software licensed under the **GNU Affero General Public License v3.0 ([LICENSE](./LICENSE))**.

- **Free for individuals, researchers, educators, and open-source builders:** You are free to download, run, study, modify, and redistribute this software and its local LLM pipelines.
- **Copyleft / Network Use:** If you modify this software and distribute it—or deploy a modified version as a network service / API / application—you must make your complete corresponding source code available under the same **AGPL-3.0** license.

### Commercial & Enterprise Licensing
If your organization wants to embed the **Cognitive Reasoning Engine** (or derivatives/pipelines built from it) inside a **proprietary, closed-source product or commercial AI stack** without the open-source disclosure obligations of AGPL-3.0—or to inquire about custom enterprise licensing or IP acquisition—please contact **David Grooms / MindxCorp** via GitHub ([@MindxCorp](https://github.com/MindxCorp)).
