# llm/chat_solver.py
"""
Chat Solver: High-Level Problem Analyzer and Multi-Modality Logical Reasoner.
Orchestrates:
1. Structural Modality Classification (detecting which of the 11 reasoning frameworks applies).
2. Formal Chain-of-Thought Prompt Synthesis.
3. Fast execution via Ollama (using mind-reasoner:latest or deepseek-r1:14b).
4. Parse and separation of <think> deliberation, [FORMAL REASONING: <TYPE>], and final verified answer.
"""

import re
import time
import json
import urllib.request
import urllib.error
from typing import Dict, Any, Tuple, Optional
from pathlib import Path

from llm.llm_utils import get_formal_cot_instruction

# Supported 11 Logical Reasoning Modalities
MODALITIES = {
    "symbolic_logic": {
        "label": "Symbolic Logic",
        "description": "Translates premises into formal propositional/predicate notation, applying truth tables and inference rules."
    },
    "deduction": {
        "label": "Deductive Reasoning",
        "description": "Derives logically necessary consequences from universal laws and minor case instantiations."
    },
    "abduction": {
        "label": "Abductive Inference",
        "description": "Infers the most parsimonious, sufficient explanation (inference to the best explanation) for surprising observations."
    },
    "causal_induction": {
        "label": "Causal Induction",
        "description": "Applies Mill's Methods to isolate genuine invariant causal mechanisms from spurious correlation."
    },
    "counterfactual": {
        "label": "Counterfactual Reasoning",
        "description": "Evaluates hypothetical interventions (Pearl's do-calculus: what would have happened if X had been different?)."
    },
    "analogical": {
        "label": "Analogical Reasoning",
        "description": "Constructs relational structural isomorphisms mapping a source/base domain onto a target domain."
    },
    "contrastive": {
        "label": "Contrastive Explanation",
        "description": "Isolates the critical causal difference explaining why Fact P occurred rather than Foil Q."
    },
    "teleological": {
        "label": "Teleological Analysis",
        "description": "Analyzes the functional purpose (telos) and means-end structural utility within a larger system."
    },
    "teleo_abduction": {
        "label": "Teleo-Abductive Synthesis",
        "description": "Infers adaptive mechanisms designed to satisfy systemic or survival goals under environmental constraints."
    },
    "fuzzy_deduction": {
        "label": "Fuzzy Deduction",
        "description": "Aggregates soft evidence degrees and confidence weights to deduce the most supported conclusion."
    },
    "philosophical_deduction": {
        "label": "Philosophical Deduction",
        "description": "Applies dialectical rigor, non-contradiction, and foundational ethical/philosophical axioms to resolve dilemmas."
    }
}


def classify_reasoning_modality(question: str, domain: Optional[str] = None) -> Tuple[str, str]:
    """
    Analyzes the structure, syntactic keywords, and epistemic goal of the question
    to detect the most suitable logical reasoning modality.
    """
    q_lower = question.lower()

    # 1. Counterfactual triggers
    if any(k in q_lower for k in ["what if", "had not", "would have been", "if only", "counterfactual", "hypothetical change", "suppose instead"]):
        return (
            "counterfactual",
            "Detected counterfactual intervention query requiring Pearl's do-calculus to propagate alternate trajectories while holding background invariants constant."
        )

    # 2. Contrastive triggers
    if any(k in q_lower for k in ["rather than", "instead of", "why did x but not y", "contrast between", "difference between", "why did x occur rather than"]):
        return (
            "contrastive",
            "Detected contrastive query requiring isolation of the critical causal delta between Fact P and Foil Q."
        )

    # 3. Teleo-Abductive / Evolutionary triggers
    if any(k in q_lower for k in ["adaptive mechanism", "evolutionary advantage", "survival pressure", "darwinian", "selective pressure", "environmental challenge"]):
        return (
            "teleo_abduction",
            "Detected teleo-abductive problem requiring identification of adaptive mechanisms selected to satisfy survival or systemic goals."
        )

    # 4. Teleological triggers
    if any(k in q_lower for k in ["purpose of", "telos", "goal of", "in order to", "functional role", "what function does", "means-end"]):
        return (
            "teleological",
            "Detected teleological inquiry requiring functional means-end analysis to determine how structure serves system telos."
        )

    # 5. Analogical triggers
    if any(k in q_lower for k in ["analogous to", "is like", "analogy", "similar to", "corresponds to in", "relational mapping", "metaphor"]):
        return (
            "analogical",
            "Detected analogical problem requiring relational mapping and structural isomorphism between base and target domains."
        )

    # 6. Abductive triggers
    if any(k in q_lower for k in ["why is", "diagnose", "most likely explanation", "best hypothesis", "symptom", "unexplained observation", "what caused the monitor", "most probable cause"]):
        return (
            "abduction",
            "Detected explanatory inquiry requiring abductive inference (Occam's razor) to determine the most parsimonious hypothesis."
        )

    # 7. Causal Induction triggers
    if any(k in q_lower for k in ["causes", "causation", "leads to", "experiment shows", "correlation vs", "mill's method", "invariant mechanism", "root cause"]):
        return (
            "causal_induction",
            "Detected empirical inquiry requiring causal induction via agreement/difference analysis to isolate invariant transmission mechanisms."
        )

    # 8. Symbolic Logic triggers
    if any(k in q_lower for k in ["valid or invalid", "tautology", "modus ponens", "modus tollens", "truth table", "disjunctive syllogism", "fallacy", "premise 1", "premise 2", "p -> q", "symbolic"]):
        return (
            "symbolic_logic",
            "Detected formal propositional problem requiring symbolic translation and strict truth-valuation derivation."
        )

    # 9. Fuzzy / Probabilistic triggers
    if any(k in q_lower for k in ["confidence", "fuzzy", "likelihood degree", "probability", "soft evidence", "uncertainty degree"]):
        return (
            "fuzzy_deduction",
            "Detected probabilistic/soft constraint problem requiring fuzzy rule composition and confidence aggregation."
        )

    # 10. Philosophical / Ethical triggers
    if any(k in q_lower for k in ["moral", "ethical", "duty", "categorical imperative", "utilitarian", "deontological", "justice", "philosophical"]):
        return (
            "philosophical_deduction",
            "Detected ethical or normative problem requiring foundational axiom analysis and dialectical deduction."
        )

    # 11. Default: Classical Deduction
    return (
        "deduction",
        "Standard deductive inquiry applying universal governing principles to specific case conditions."
    )


def solve_inquiry(
    question: str,
    reasoning_type: str = "auto",
    domain: str = "general",
    model: str = "mind-reasoner:latest",
    ollama_url: str = "http://127.0.0.1:11434"
) -> Dict[str, Any]:
    """
    Executes a complete reasoning inquiry:
    1. Modality selection / classification
    2. Prompt construction with formal method constraints
    3. LLM invocation via Ollama
    4. Structured parsing of reasoning trace, internal thought, and verified answer.
    """
    t0 = time.time()

    # Determine reasoning modality
    if not reasoning_type or reasoning_type.lower() == "auto":
        detected_type, rationale = classify_reasoning_modality(question, domain)
    else:
        detected_type = reasoning_type.lower().replace("-", "_")
        rationale = f"Manually requested modality: {MODALITIES.get(detected_type, {}).get('label', detected_type)}."

    # Retrieve method-specific formal COT instructions
    formal_instruction = get_formal_cot_instruction(detected_type)

    prompt = f"""You are Mind-Reasoner, a formal neuro-symbolic reasoning engine.
Analyze and solve the following inquiry methodically.

Inquiry Domain: {domain}
Assigned Reasoning Framework: {detected_type.upper()}

Problem Description / Inquiry:
{question}

{formal_instruction}
"""

    # Dispatch to Ollama
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "top_p": 0.95
        }
    }

    raw_response = ""
    error_msg = None

    try:
        req = urllib.request.Request(
            f"{ollama_url.rstrip('/')}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_response = data.get("response", "")
    except urllib.error.URLError as e:
        # Fallback to deepseek-r1:14b if mind-reasoner tag isn't found
        if model != "deepseek-r1:14b":
            try:
                payload["model"] = "deepseek-r1:14b"
                req = urllib.request.Request(
                    f"{ollama_url.rstrip('/')}/api/generate",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=120) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    raw_response = data.get("response", "")
                    model = "deepseek-r1:14b"
            except Exception as e2:
                error_msg = f"Failed connecting to Ollama: {e2}"
        else:
            error_msg = f"Failed connecting to Ollama: {e}"
    except Exception as e:
        error_msg = str(e)

    duration = round(time.time() - t0, 2)

    if error_msg:
        return {
            "status": "error",
            "error": error_msg,
            "model": model,
            "reasoning_type": detected_type,
            "modality_label": MODALITIES.get(detected_type, {}).get("label", detected_type),
            "rationale": rationale,
            "duration_seconds": duration
        }

    # Extract <think>...</think>
    thinking = ""
    clean_text = raw_response
    think_match = re.search(r"<think>(.*?)</think>", raw_response, re.DOTALL)
    if think_match:
        thinking = think_match.group(1).strip()
        clean_text = raw_response.replace(think_match.group(0), "").strip()

    # Extract [FORMAL REASONING: ...]
    formal_cot = ""
    cot_match = re.search(r"(\[FORMAL REASONING:.*?\][\s\S]*?)(?=Answer:|$)", clean_text, re.IGNORECASE)
    if cot_match:
        formal_cot = cot_match.group(1).strip()

    # Extract Answer
    answer = ""
    ans_match = re.search(r"Answer:\s*(.*)", clean_text, re.IGNORECASE)
    if ans_match:
        answer = ans_match.group(1).strip()
    elif not formal_cot:
        answer = clean_text

    return {
        "status": "success",
        "model": model,
        "reasoning_type": detected_type,
        "modality_label": MODALITIES.get(detected_type, {}).get("label", detected_type),
        "modality_description": MODALITIES.get(detected_type, {}).get("description", ""),
        "rationale": rationale,
        "formal_cot": formal_cot or clean_text,
        "thinking": thinking,
        "answer": answer or "See formal derivation above.",
        "duration_seconds": duration
    }
