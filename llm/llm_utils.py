# llm/llm_utils.py
import re


def get_formal_cot_instruction(reasoning_type: str) -> str:
    """Returns method-specific formal Chain-of-Thought (COT) instructions."""
    r_type = (reasoning_type or "deduction").lower()

    if r_type == "symbolic_logic":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: SYMBOLIC_LOGIC]
1. Formalize Premises: Translate natural language premises into propositional logic (e.g., P -> Q, P).
2. Candidate Conclusion: State target proposition symbolically.
3. Inference Derivation: Apply formal rules (Modus Ponens, Modus Tollens, Disjunctive Syllogism) or identify formal fallacy (Affirming Consequent, Denying Antecedent).
4. Truth Evaluation: State validity across all truth valuations.

Answer: VALID or INVALID
"""

    if r_type == "deduction":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: DEDUCTION]
1. Major Premise (Universal Law): State the governing universal rule.
2. Minor Premise (Instantiation): Map the specific case/subject to the rule.
3. Inference Rule Applied: Specify formal rule (e.g. Universal Instantiation, Modus Ponens).
4. Derived Conclusion: State the logically necessary deduction.

Answer: <concise answer>
"""

    if r_type == "abduction":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: ABDUCTION]
1. Observation (O): Isolate the unexplained phenomenon.
2. Background Constraints (B): State known facts and system constraints.
3. Candidate Hypotheses: Enumerate competing candidate explanations (H1, H2, ...).
4. Parsimony & Explanatory Scope: Eliminate insufficient or overly complex hypotheses via Occam's razor.
5. Best Explanation: Select the most probable, sufficient, and parsimonious explanation.

Answer: <inferred explanation>
"""

    if r_type == "causal_induction":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: CAUSAL_INDUCTION]
1. Empirical Observations: Itemize observed cause-and-effect occurrences.
2. Invariant Isolation: Apply Mill's Methods (Agreement/Difference) across observations.
3. Causal Mechanism: Identify direct transmission mechanism vs spurious correlation.
4. Invariant Law: State the induced causal rule.

Answer: <root causal mechanism>
"""

    if r_type == "counterfactual":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: COUNTERFACTUAL]
1. Factual Base: State observed factual condition X = x and observed outcome Y = y.
2. Structural Causal Graph: Identify causal pathway X -> M -> Y.
3. Counterfactual Intervention: Apply intervention do(X = x').
4. Invariant Background Conditions: Hold exogenous background factors constant.
5. Counterfactual Trajectory: Propagate intervention to deduce alternate outcome Y'.

Answer: <counterfactual outcome>
"""

    if r_type == "analogical":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: ANALOGICAL]
1. Base Domain Structure: Define relational system in source domain R(A, B).
2. Target Domain Structure: Identify corresponding elements in target domain.
3. Relational Isomorphism: Map relations preserving structural hierarchy (f: Base -> Target).
4. Candidate Inference: Project the mapped relational role onto target query.

Answer: <analogical completion>
"""

    if r_type == "contrastive":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: CONTRASTIVE]
1. Contrast Pair: Define Case A (Fact P, Outcome 1) and Case B (Foil Q, Outcome 2).
2. Shared Baseline: Identify common background factors between both cases.
3. Differentiating Factor (Delta): Isolate the critical causal difference between Fact and Foil.
4. Explanatory Divergence: Demonstrate how Delta causally accounts for Outcome 1 rather than Outcome 2.

Answer: <differentiating factor>
"""

    if r_type == "teleological":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: TELEOLOGICAL]
1. System Telos (Goal): State primary goal or functional requirement of host system.
2. Structural Mechanism: Specify observed feature, anatomical structure, or rule.
3. Means-End Analysis: Show how structure serves as an optimal or necessary means to achieve Goal.
4. Functional Purpose: Deduce the ultimate functional rationale within the host system.

Answer: <functional purpose>
"""

    if r_type == "fuzzy_deduction":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: FUZZY_DEDUCTION]
1. Soft Evidence: Extract fuzzy or probabilistic observations.
2. Applicable Rules: Match observations to rules with confidence weights.
3. Confidence Aggregation: Combine evidence degrees (min/product composition).
4. Defuzzified Deduction: State the conclusion with maximal evidential support.

Answer: <most probable conclusion>
"""

    if r_type == "philosophical_deduction":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: PHILOSOPHICAL_DEDUCTION]
1. Foundational Axioms / Principles: State explicit ethical or philosophical premises.
2. Conceptual Analysis: Define key boundary terms and duties/rights.
3. Dialectical Deduction: Apply non-contradiction and logical derivation to the case.
4. Philosophical Verdict: State the necessary ethical/philosophical conclusion.

Answer: <deduced verdict>
"""

    if r_type == "induction":
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: INDUCTION]
1. Base Cases: Itemize specific sequence points or observational instances.
2. Pattern Invariant: Identify recursive formula or invariant transformation.
3. Universal Generalization: Induce universal rule governing all cases.

Answer: <induced general invariant rule>
"""

    if r_type in {"teleo-abduction", "teleo_abduction"}:
        return """
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: TELEO_ABDUCTION]
1. Environmental Challenge / Observation: Identify environmental pressure or phenomenon O.
2. Teleological Constraint: Identify survival, efficiency, or operational objective G.
3. Candidate Adaptive Mechanisms: Enumerate candidate physiological, systemic, or behavioral mechanisms.
4. Optimal Means-End Selection: Select the mechanism that best satisfies the teleological constraint.

Answer: <inferred adaptive mechanism>
"""

    return f"""
Provide your formal derivation strictly in the following format:
[FORMAL REASONING: {r_type.upper()}]
1. Premise / Context Analysis: State key initial conditions.
2. Reasoning Transformation: Apply formal derivation rules.
3. Conclusion: State the deduced conclusion.

Answer: <concise answer>
"""


def build_tool_aware_prompt(task):
    reasoning_type = task.get("reasoning_type", "general").lower()
    subtype = (task.get("reasoning_subtype") or "").lower()
    domain = task.get("domain", "general")

    program = task.get("program", "")
    input_val = task.get("input", "")
    output_val = task.get("expected_output", task.get("output", ""))
    reasoning_path = "\n".join(task.get("reasoning_path", []))
    examples = task.get("examples", [])

    tools_doc = """
🛠 Tools Available:
- triplet_executor(p, i, o): Check if program p on input i produces output o.
- dag_explorer(entity, question): Explore cause/effect.
- symbolic_planner(goal, facts): Infer actions to achieve a goal.
- symbolic_verifier(premises, conclusion): Mathematically check if conclusion follows from premises.
"""

    # Parse structured dict from input if available
    in_dict = {}
    if isinstance(input_val, dict):
        in_dict = input_val
    elif isinstance(input_val, str) and input_val.strip().startswith("{"):
        try:
            import json
            in_dict = json.loads(input_val)
        except Exception:
            in_dict = {}

    # === Symbolic & Propositional Logic ===
    if reasoning_type == "symbolic_logic":
        premises_nl = in_dict.get("premises", task.get("premises", []))
        premises_sym = in_dict.get("premises_symbolic", task.get("symbolic", []))
        conclusion_nl = in_dict.get("conclusion", task.get("conclusion", ""))
        conclusion_sym = in_dict.get("conclusion_symbolic", "")

        premise_lines = []
        for i, p in enumerate(premises_nl):
            sym_label = f"[{premises_sym[i]}] " if i < len(premises_sym) else ""
            premise_lines.append(f"Premise {i+1}: {sym_label}{p}")
        premises_formatted = "\n".join(premise_lines)

        conclusion_formatted = f"[{conclusion_sym}] {conclusion_nl}" if conclusion_sym else conclusion_nl

        example_text = ""
        if examples:
            for ex in examples:
                ex_sym_list = ex.get("premises_symbolic", [])
                example_text += f"\n--- Example ---\nPremises:\n" + "\n".join(
                    f"  - [{ex_sym_list[j] if j < len(ex_sym_list) else ''}] {p}"
                    for j, p in enumerate(ex.get("premises", []))
                ) + f"\nCandidate Conclusion: {ex.get('conclusion')}\nReasoning: {ex.get('reasoning', '')}\nAnswer: {ex.get('output')}\n"

        return tools_doc + f"""
You are a formal propositional logic reasoner in the {domain} domain.

Your task is to evaluate the following premises and determine whether the candidate conclusion necessarily follows by the rules of formal logic.

Premises:
{premises_formatted}

Candidate Conclusion:
{conclusion_formatted}
{example_text}
""" + get_formal_cot_instruction("symbolic_logic")

    # === Philosophical Deduction ===
    if reasoning_type == "philosophical_deduction":
        premise_text = "\n".join(f"- {p}" for p in (in_dict.get("premises") or task.get("premises", [])))
        question = in_dict.get("question") or task.get("question", "")
        example_text = ""
        if examples:
            for ex in examples:
                example_text += f"\nExample:\nPremises:\n"
                example_text += "\n".join(f"  {p}" for p in ex.get("premises", []))
                example_text += f"\nQuestion: {ex.get('question')}\nAnswer: {ex.get('answer')}\n"

        return tools_doc + f"""
You are a philosophical deduction reasoner in the {domain} domain.

Your task is to evaluate abstract premises and determine if a logical conclusion follows.

Premises:
{premise_text}

Question:
{question}
{example_text}
""" + get_formal_cot_instruction("philosophical_deduction")

    if subtype == "negate_output":
        return tools_doc + f"""
You are a counterfactual reasoning engine in the {domain} domain.

Program:
{program}

Input: {input_val}
Actual Output: {task.get("actual_output", "")}
Counterfactual Output: {output_val}

What input or conditions might have changed to make this happen?
""" + get_formal_cot_instruction("counterfactual")

    if subtype == "goal-directed":
        goal = in_dict.get("goal") or task.get("goal", "")
        facts = ", ".join(in_dict.get("facts") or task.get("facts", []))
        return tools_doc + f"""
You are a teleological reasoning engine in the {domain} domain.

Goal: {goal}
Current State: [{facts}]

Infer the actions or steps that would achieve this goal.
""" + get_formal_cot_instruction("teleological")

    if subtype == "map_similarity":
        return tools_doc + f"""
You are an analogical reasoner in the {domain} domain.

Source Program:
{task.get('source_program', '')}
Source Example: input={task.get('source_input', '')} -> output={task.get('source_output', '')}

Target Input: {task.get('target_input', '')}
""" + get_formal_cot_instruction("analogical")

    if reasoning_type == "deduction":
        premises = in_dict.get("premises") or task.get("premises", [])
        question = in_dict.get("question") or task.get("question", "What follows from the premises?")
        prem_formatted = "\n".join(f"- {p}" for p in premises) if isinstance(premises, list) else str(premises)
        return tools_doc + f"""
You are a formal deductive reasoning engine operating in the {domain} domain.

Premises:
{prem_formatted}

Question:
{question}
""" + get_formal_cot_instruction("deduction")

    if reasoning_type == "abduction":
        obs = in_dict.get("observation") or task.get("observation", str(input_val))
        facts = in_dict.get("known_facts") or task.get("known_facts", [])
        question = in_dict.get("question") or task.get("question", "What is the best explanation?")
        facts_formatted = "\n".join(f"- {f}" for f in facts) if isinstance(facts, list) else str(facts)
        return tools_doc + f"""
You are an abductive reasoning engine (inference to the best explanation) in the {domain} domain.

Observation:
{obs}

Known Facts & Constraints:
{facts_formatted}

Question:
{question}
""" + get_formal_cot_instruction("abduction")

    if reasoning_type in {"teleo-abduction", "teleo_abduction"}:
        goal = in_dict.get("goal") or task.get("goal", "")
        obs = in_dict.get("observations") or in_dict.get("observation") or task.get("observations", str(input_val))
        question = in_dict.get("question") or task.get("question", "What is the most plausible mechanism to achieve this goal?")
        obs_formatted = "\n".join(f"- {o}" for o in obs) if isinstance(obs, list) else str(obs)
        return tools_doc + f"""
You are a teleo-abductive reasoning engine operating in the {domain} domain.

System Goal / Constraint:
{goal}

Observations:
{obs_formatted}

Question:
{question}
""" + get_formal_cot_instruction("teleo-abduction")

    if reasoning_type == "causal_induction":
        obs = in_dict.get("observation") or task.get("observation", str(input_val))
        question = in_dict.get("question") or task.get("question", "What caused this outcome?")
        ex_lines = []
        for ex in examples:
            if isinstance(ex, dict) and "cause" in ex and "effect" in ex:
                ex_lines.append(f"- Cause: {ex['cause']} -> Effect: {ex['effect']}")
            elif isinstance(ex, dict) and "input" in ex:
                ex_lines.append(f"- Input: {ex['input']} -> Output: {ex.get('output')}")
        ex_formatted = "\n".join(ex_lines)
        return tools_doc + f"""
You are a causal induction engine in the {domain} domain.

Prior Cause-and-Effect Observations:
{ex_formatted}

New Observation:
{obs}

Question:
{question}
""" + get_formal_cot_instruction("causal_induction")

    if reasoning_type == "fuzzy_deduction":
        obs = in_dict.get("observation") or task.get("observation", str(input_val))
        rules = in_dict.get("available_rules") or task.get("available_rules", [])
        question = in_dict.get("question") or task.get("question", "What is the most likely conclusion?")
        rules_formatted = "\n".join(f"- {r}" for r in rules) if isinstance(rules, list) else str(rules)
        return tools_doc + f"""
You are a fuzzy logic and soft reasoning engine in the {domain} domain.

Available Confidence Rules:
{rules_formatted}

Observation:
{obs}

Question:
{question}
""" + get_formal_cot_instruction("fuzzy_deduction")

    if reasoning_type == "counterfactual":
        scenario = in_dict.get("actual_scenario") or task.get("actual_scenario", str(input_val))
        question = in_dict.get("question") or task.get("question", "What would have happened if conditions differed?")
        actual_out = task.get("actual_output", "")
        return tools_doc + f"""
You are a counterfactual causal reasoning engine in the {domain} domain.

Actual Scenario:
{scenario}

Observed Outcome:
{actual_out}

Counterfactual Intervention:
{question}
""" + get_formal_cot_instruction("counterfactual")

    if reasoning_type == "analogical":
        analogy = in_dict.get("analogy") or task.get("analogy", str(input_val))
        question = in_dict.get("question") or task.get("question", "Complete the analogy.")
        return tools_doc + f"""
You are an analogical structure-mapping engine in the {domain} domain.

Analogy:
{analogy}

Task:
{question}
""" + get_formal_cot_instruction("analogical")

    if reasoning_type == "contrastive":
        scenario = in_dict.get("scenario") or in_dict.get("scenario_1") or task.get("scenario", str(input_val))
        question = in_dict.get("question") or task.get("question", "What accounts for the difference?")
        return tools_doc + f"""
You are a contrastive differential reasoning engine in the {domain} domain.

Contrasting Scenario:
{scenario}

Question:
{question}
""" + get_formal_cot_instruction("contrastive")

    if reasoning_type == "teleological":
        structure = in_dict.get("structure") or task.get("structure", str(input_val))
        question = in_dict.get("question") or task.get("question", "What purpose does this serve?")
        return tools_doc + f"""
You are a teleological functional reasoning engine in the {domain} domain.

Observed Structure / Mechanism:
{structure}

Question:
{question}
""" + get_formal_cot_instruction("teleological")

    if reasoning_type == "induction":
        obs = in_dict.get("observations") or task.get("observations", [])
        question = in_dict.get("question") or task.get("question", "What general rule can be induced?")
        obs_formatted = "\n".join(f"- {o}" for o in obs) if isinstance(obs, list) else str(obs)
        return tools_doc + f"""
You are an inductive generalization engine in the {domain} domain.

Observed Pattern / Sequence:
{obs_formatted}

Question:
{question}
""" + get_formal_cot_instruction("induction")

    # Default fallback prompt
    return tools_doc + f"""
You are a reasoning engine in the {domain} domain solving a {reasoning_type} problem.

Input:
{input_val}
""" + get_formal_cot_instruction(reasoning_type)


def parse_llm_output(reply):
    if not isinstance(reply, str):
        return {
            "answer": "ERROR",
            "reasoning_path": [],
            "tool_call": None,
            "raw": str(reply)
        }

    raw = reply.strip()
    think_text = ""
    content_text = raw

    # Isolate internal model scratchpad (<think> tags from DeepSeek-R1 / thinking models)
    if "<think>" in raw and "</think>" in raw:
        parts = raw.split("</think>", 1)
        think_text = parts[0].replace("<think>", "").strip()
        content_text = parts[1].strip()

    answer = "UNKNOWN"
    formal_lines = []

    content_lines = content_text.splitlines() if content_text else raw.splitlines()

    for line in content_lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        # Check for answer keyword
        m = re.search(r'(?:\*\*)?answer(?:\*\*)?:\s*(.*)', line_clean, re.IGNORECASE)
        if m:
            extracted = m.group(1).strip().strip('*').strip()
            if extracted:
                answer = extracted
            continue
        formal_lines.append(line_clean)

    # Fallback to think_text only if content_text was completely empty
    if not formal_lines and think_text:
        formal_lines = [l.strip() for l in think_text.splitlines() if l.strip()]

    # If answer remains UNKNOWN after think tags, check for standalone verdicts (PASS, FAIL, VALID, INVALID)
    if answer == "UNKNOWN" and content_lines:
        for line in reversed(content_lines):
            line_clean = line.strip().strip('*').strip()
            if line_clean.upper() in {"VALID", "INVALID", "PASS", "FAIL"}:
                answer = line_clean.upper()
                break

    # Try to extract from triplet_executor if answer is not numeric
    if "triplet_executor" in answer:
        match = re.search(r'triplet_executor\([^,]+,\s*([^,]+),', answer)
        if match:
            answer = match.group(1).strip()

    return {
        "answer": answer,
        "reasoning_path": formal_lines if formal_lines else [content_text],
        "tool_call": None,
        "raw": reply
    }



