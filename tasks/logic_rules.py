# tasks/logic_rules.py
"""
Programmatic Propositional & Deductive Logic Task Generator
Powered by SymPy logic.
Generates thousands of unique, multi-step deductive proofs, syllogisms, and fallacies
across diverse domains with mathematical ground truth validation and counter-example generation.
"""

import uuid
import random
import sys
import os
from pathlib import Path
from typing import Dict, List, Tuple, Any

# Ensure root workspace is on sys.path
root_dir = str(Path(__file__).resolve().parent.parent)
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from sympy import symbols, Symbol
from sympy.logic.boolalg import And, Or, Not, Implies, Equivalent, Boolean
from tools.symbolic_verifier import verify_argument

# --- Domain Proposition Banks ---
DOMAIN_PROPOSITIONS: Dict[str, List[str]] = {
    "computer_science": [
        "the memory cache is primed",
        "query latency drops below 20ms",
        "database connection pool is exhausted",
        "requests are throttled at the gateway",
        "the circuit breaker triggers",
        "fallback cache serves stale data",
        "garbage collector runs a major pause",
        "throughput exceeds the provisioned threshold",
        "node synchronization is completed",
        "distributed lock is acquired",
        "re-indexing operation finishes",
        "the message queue reaches capacity"
    ],
    "physics": [
        "net external force on the particle is non-zero",
        "the particle undergoes acceleration",
        "the kinetic energy is conserved",
        "the collision is classified as perfectly elastic",
        "the system temperature reaches absolute zero",
        "entropy of the isolated system increases",
        "magnetic flux through the wire loop varies",
        "an electromotive force is induced",
        "the photon wavelength decreases",
        "light undergoes gravitational lensing",
        "superconducting state is established"
    ],
    "ethics": [
        "an action maximizes overall wellbeing",
        "the utilitarian criterion is satisfied",
        "individual bodily autonomy is violated",
        "the act violates the categorical imperative",
        "informed consent is legitimately granted",
        "moral culpability is established",
        "retributive justice is demanded",
        "the principle of double effect applies",
        "the moral agent acts under duress"
    ],
    "biology": [
        "substrate concentration reaches saturation",
        "enzyme activity reaches maximum velocity",
        "temperature exceeds the critical denaturation point",
        "tertiary protein structure uncoils",
        "cellular respiration operates aerobically",
        "lactic acid accumulates in muscle tissue",
        "membrane potential reaches the action threshold",
        "voltage-gated ion channels open",
        "hormone binds to the extracellular receptor"
    ],
    "philosophy": [
        "cogito premise is accepted",
        "epistemic certainty is achieved",
        "solipsistic doubt is refuted",
        "sensory experience is reliable",
        "the external world exists independently",
        "rational induction is justified",
        "determinism governs physical causality",
        "moral responsibility remains coherent"
    ],
    "legal": [
        "the defendant acted with mens rea",
        "the burden of proof beyond reasonable doubt is met",
        "a valid written contract was executed",
        "consideration was provided by both parties",
        "a material breach of contract occurred",
        "injunctive relief is legally warranted",
        "the statute of limitations has expired",
        "evidence is excluded under the hearsay doctrine"
    ],
    "math": [
        "an integer n is divisible by 4",
        "the integer n is even",
        "the matrix determinant is non-zero",
        "the matrix has full column rank",
        "the linear transformation is invertible",
        "the sequence converges monotonically",
        "the function is uniformly continuous",
        "the real-valued function is differentiable",
        "the eigenvalues are all strictly positive"
    ],
    "general": [
        "heavy rain falls on the mountains",
        "the river level rises past the flood stage",
        "the evacuation sirens sound",
        "residents move to higher ground",
        "the bridge is closed to traffic",
        "the supply convoy is delayed",
        "electrical power is shut down safely"
    ]
}


def to_symbolic_str(expr: Boolean) -> str:
    """Formats a SymPy boolean expression into standard logic symbols."""
    if isinstance(expr, Symbol):
        return str(expr)
    if isinstance(expr, Not):
        return f"¬{to_symbolic_str(expr.args[0])}"
    if isinstance(expr, And):
        return "(" + " ∧ ".join(to_symbolic_str(a) for a in expr.args) + ")"
    if isinstance(expr, Or):
        return "(" + " ∨ ".join(to_symbolic_str(a) for a in expr.args) + ")"
    if isinstance(expr, Implies):
        return f"({to_symbolic_str(expr.args[0])} → {to_symbolic_str(expr.args[1])})"
    if isinstance(expr, Equivalent):
        return f"({to_symbolic_str(expr.args[0])} ↔ {to_symbolic_str(expr.args[1])})"
    return str(expr)


def render_natural_language(expr: Boolean, var_map: Dict[str, str]) -> str:
    """Translates a SymPy boolean expression into fluent natural language."""
    if isinstance(expr, Symbol):
        return var_map[str(expr)].capitalize() + "."
    if isinstance(expr, Not):
        inner = expr.args[0]
        if isinstance(inner, Symbol):
            return f"It is not the case that {var_map[str(inner)]}."
        else:
            inner_nl = render_natural_language(inner, var_map).rstrip(".")
            return f"It is not the case that ({inner_nl.lower()})."
    if isinstance(expr, Implies):
        ant = expr.args[0]
        con = expr.args[1]
        ant_txt = var_map[str(ant)] if isinstance(ant, Symbol) else render_natural_language(ant, var_map).rstrip(".").lower()
        con_txt = var_map[str(con)] if isinstance(con, Symbol) else render_natural_language(con, var_map).rstrip(".").lower()
        return f"If {ant_txt}, then {con_txt}."
    if isinstance(expr, Or):
        parts = [var_map[str(a)] if isinstance(a, Symbol) else render_natural_language(a, var_map).rstrip(".").lower() for a in expr.args]
        return f"Either {' or '.join(parts)}."
    if isinstance(expr, And):
        parts = [var_map[str(a)] if isinstance(a, Symbol) else render_natural_language(a, var_map).rstrip(".").lower() for a in expr.args]
        return f"Both {' and '.join(parts)}."
    if isinstance(expr, Equivalent):
        p1 = var_map[str(expr.args[0])] if isinstance(expr.args[0], Symbol) else render_natural_language(expr.args[0], var_map).rstrip(".").lower()
        p2 = var_map[str(expr.args[1])] if isinstance(expr.args[1], Symbol) else render_natural_language(expr.args[1], var_map).rstrip(".").lower()
        return f"{p1.capitalize()} if and only if {p2}."
    return str(expr)


# =========================================================================
# Rule Builders (Valid & Fallacies)
# =========================================================================

def rule_modus_ponens(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Implies(P, Q), P]
    conclusion_sym = Q
    proof = [
        "1. Premise: P → Q",
        "2. Premise: P",
        "3. By Modus Ponens on (1) and (2), we derive Q."
    ]
    return "modus_ponens", premises_sym, conclusion_sym, var_map, proof, 1


def rule_modus_tollens(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Implies(P, Q), Not(Q)]
    conclusion_sym = Not(P)
    proof = [
        "1. Premise: P → Q",
        "2. Premise: ¬Q",
        "3. By Modus Tollens on (1) and (2), we derive ¬P."
    ]
    return "modus_tollens", premises_sym, conclusion_sym, var_map, proof, 2


def rule_hypothetical_syllogism(domain_props: List[str]):
    p_txt, q_txt, r_txt = random.sample(domain_props, 3)
    P, Q, R = symbols("P Q R")
    var_map = {"P": p_txt, "Q": q_txt, "R": r_txt}
    premises_sym = [Implies(P, Q), Implies(Q, R), P]
    conclusion_sym = R
    proof = [
        "1. Premise: P → Q",
        "2. Premise: Q → R",
        "3. Premise: P",
        "4. By Modus Ponens on (1) and (3), derive Q.",
        "5. By Modus Ponens on (2) and (4), derive R."
    ]
    return "hypothetical_syllogism", premises_sym, conclusion_sym, var_map, proof, 3


def rule_disjunctive_syllogism(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Or(P, Q), Not(P)]
    conclusion_sym = Q
    proof = [
        "1. Premise: P ∨ Q",
        "2. Premise: ¬P",
        "3. By Disjunctive Syllogism on (1) and (2), we derive Q."
    ]
    return "disjunctive_syllogism", premises_sym, conclusion_sym, var_map, proof, 2


def rule_constructive_dilemma(domain_props: List[str]):
    p_txt, q_txt, r_txt, s_txt = random.sample(domain_props, 4)
    P, Q, R, S = symbols("P Q R S")
    var_map = {"P": p_txt, "Q": q_txt, "R": r_txt, "S": s_txt}
    premises_sym = [Implies(P, Q), Implies(R, S), Or(P, R)]
    conclusion_sym = Or(Q, S)
    proof = [
        "1. Premise: P → Q",
        "2. Premise: R → S",
        "3. Premise: P ∨ R",
        "4. By Constructive Dilemma across (1), (2), and (3), we derive Q ∨ S."
    ]
    return "constructive_dilemma", premises_sym, conclusion_sym, var_map, proof, 5


def rule_destructive_dilemma(domain_props: List[str]):
    p_txt, q_txt, r_txt, s_txt = random.sample(domain_props, 4)
    P, Q, R, S = symbols("P Q R S")
    var_map = {"P": p_txt, "Q": q_txt, "R": r_txt, "S": s_txt}
    premises_sym = [Implies(P, Q), Implies(R, S), Or(Not(Q), Not(S))]
    conclusion_sym = Or(Not(P), Not(R))
    proof = [
        "1. Premise: P → Q",
        "2. Premise: R → S",
        "3. Premise: ¬Q ∨ ¬S",
        "4. By Destructive Dilemma across (1), (2), and (3), we derive ¬P ∨ ¬R."
    ]
    return "destructive_dilemma", premises_sym, conclusion_sym, var_map, proof, 6


def rule_de_morgans(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Not(And(P, Q)), P]
    conclusion_sym = Not(Q)
    proof = [
        "1. Premise: ¬(P ∧ Q)",
        "2. By De Morgan's Law on (1): ¬P ∨ ¬Q",
        "3. Premise: P (which is ¬¬P)",
        "4. By Disjunctive Syllogism on (2) and (3), we derive ¬Q."
    ]
    return "de_morgans_inference", premises_sym, conclusion_sym, var_map, proof, 4


def rule_chained_multi_step(domain_props: List[str], length: int = 4):
    """Generates an N-step deductive reasoning chain."""
    props = random.sample(domain_props, length + 1)
    syms = [symbols(f"X{i}") for i in range(length + 1)]
    var_map = {str(syms[i]): props[i] for i in range(length + 1)}

    premises_sym = []
    # Chain: X0 -> X1, X1 -> X2, ..., X_{n-1} -> Xn
    for i in range(length):
        premises_sym.append(Implies(syms[i], syms[i+1]))
    premises_sym.append(syms[0])  # Seed initial true fact

    conclusion_sym = syms[length]
    proof = [
        f"1. Premise: {to_symbolic_str(syms[0])}",
    ]
    for i in range(length):
        proof.append(f"{i+2}. Premise: {to_symbolic_str(syms[i])} → {to_symbolic_str(syms[i+1])}")
    proof.append(f"{length+2}. Through successive Modus Ponens from X0 through X{length}, derive {to_symbolic_str(syms[length])}.")

    return f"chained_deduction_len_{length}", premises_sym, conclusion_sym, var_map, proof, min(10, length + 2)


# --- Fallacies (Invalid Inferences) ---

def fallacy_affirming_the_consequent(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Implies(P, Q), Q]
    conclusion_sym = P  # Fallacy!
    proof = [
        "Fallacy of Affirming the Consequent:",
        "Given P → Q and Q, P does not necessarily follow.",
        "Q could be true due to factors other than P."
    ]
    return "fallacy_affirming_consequent", premises_sym, conclusion_sym, var_map, proof, 3


def fallacy_denying_the_antecedent(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Implies(P, Q), Not(P)]
    conclusion_sym = Not(Q)  # Fallacy!
    proof = [
        "Fallacy of Denying the Antecedent:",
        "Given P → Q and ¬P, ¬Q does not necessarily follow.",
        "Q might still be true via an alternate cause."
    ]
    return "fallacy_denying_antecedent", premises_sym, conclusion_sym, var_map, proof, 3


def fallacy_affirming_a_disjunct(domain_props: List[str]):
    p_txt, q_txt = random.sample(domain_props, 2)
    P, Q = symbols("P Q")
    var_map = {"P": p_txt, "Q": q_txt}
    premises_sym = [Or(P, Q), P]
    conclusion_sym = Not(Q)  # Fallacy in standard inclusive disjunction!
    proof = [
        "Fallacy of Affirming a Disjunct:",
        "In propositional logic, ∨ is inclusive (P ∨ Q allows both P and Q to be true).",
        "Knowing P is true does not imply Q is false."
    ]
    return "fallacy_affirming_disjunct", premises_sym, conclusion_sym, var_map, proof, 4


def fallacy_broken_chain(domain_props: List[str]):
    p_txt, q_txt, r_txt, s_txt = random.sample(domain_props, 4)
    P, Q, R, S = symbols("P Q R S")
    var_map = {"P": p_txt, "Q": q_txt, "R": r_txt, "S": s_txt}
    premises_sym = [Implies(P, Q), Implies(R, S), P]
    conclusion_sym = S  # Fallacy: disconnected middle terms!
    proof = [
        "Fallacy of Unconnected Implication:",
        "P leads to Q, but Q does not connect to R or S. S is unsupported."
    ]
    return "fallacy_broken_chain", premises_sym, conclusion_sym, var_map, proof, 4


ALL_BUILDERS = [
    rule_modus_ponens,
    rule_modus_tollens,
    rule_hypothetical_syllogism,
    rule_disjunctive_syllogism,
    rule_constructive_dilemma,
    rule_destructive_dilemma,
    rule_de_morgans,
    rule_chained_multi_step,
    fallacy_affirming_the_consequent,
    fallacy_denying_the_antecedent,
    fallacy_affirming_a_disjunct,
    fallacy_broken_chain
]


def generate_logic_rules_task(domain: str = "logic", subtype: str = None, complexity: int = None) -> Dict[str, Any]:
    """
    Main generator function for symbolic logic tasks.
    Dynamically generates combinatorial premises, performs SymPy SAT verification,
    and returns a fully structured, verifiably sound task triplet.
    """
    # Normalize domain
    domain_key = domain.lower() if domain.lower() in DOMAIN_PROPOSITIONS else "general"
    props = DOMAIN_PROPOSITIONS[domain_key]

    # Pick builder based on subtype or random
    builder = None
    if subtype:
        sub_tokens = [w for w in subtype.lower().split("_") if w]
        for b in ALL_BUILDERS:
            if all(t in b.__name__.lower() for t in sub_tokens):
                builder = b
                break
    if not builder:
        # Balance valid and fallacy cases
        builder = random.choice(ALL_BUILDERS)

    # Execute builder
    if builder == rule_chained_multi_step:
        chain_len = max(2, min(complexity or random.randint(2, 5), 6))
        rule_name, prem_sym, conc_sym, var_map, proof, cx = builder(props, length=chain_len)
    else:
        rule_name, prem_sym, conc_sym, var_map, proof, cx = builder(props)

    # Deterministic SymPy Verification
    res = verify_argument(prem_sym, conc_sym)
    is_valid = res["valid"]
    expected_output = "VALID" if is_valid else "INVALID"

    # Natural Language translation
    nl_premises = [render_natural_language(p, var_map) for p in prem_sym]
    nl_conclusion = render_natural_language(conc_sym, var_map)

    # Symbolic strings
    sym_premises = [to_symbolic_str(p) for p in prem_sym]
    sym_conclusion = to_symbolic_str(conc_sym)

    # Examples for student in-context prompting
    examples = [
        {
            "premises": ["If it rains, the ground gets wet.", "It rains."],
            "premises_symbolic": ["P → Q", "P"],
            "conclusion": "The ground gets wet.",
            "conclusion_symbolic": "Q",
            "reasoning": "By Modus Ponens, P and P → Q strictly entails Q.",
            "output": "VALID"
        },
        {
            "premises": ["If it rains, the ground gets wet.", "The ground gets wet."],
            "premises_symbolic": ["P → Q", "Q"],
            "conclusion": "It rains.",
            "conclusion_symbolic": "P",
            "reasoning": "Affirming the consequent fallacy. The ground could be wet for another reason (e.g. a sprinkler).",
            "output": "INVALID"
        }
    ]

    task_id = str(uuid.uuid4())
    task_input = {
        "premises": nl_premises,
        "premises_symbolic": sym_premises,
        "conclusion": nl_conclusion,
        "conclusion_symbolic": sym_conclusion,
        "domain": domain_key,
        "variable_grounding": var_map,
        "question": f"Given the premises in {domain_key}, does the candidate conclusion follow logically? Answer VALID or INVALID."
    }

    return {
        "task_id": task_id,
        "reasoning_type": "symbolic_logic",
        "reasoning_subtype": rule_name,
        "domain": domain_key,
        "complexity_score": cx,
        "program": None,
        "input": task_input,
        "expected_output": expected_output,
        "is_valid": is_valid,
        "counter_example": res.get("counter_example"),
        "formal_proof": proof,
        "examples": examples,
        "description": f"Evaluate formal validity of propositional argument in {domain_key} using {rule_name}."
    }


if __name__ == "__main__":
    task = generate_logic_rules_task("computer_science")
    print(f"Generated Task ({task['reasoning_subtype']}):")
    print("Premises:")
    for nl, sym in zip(task["input"]["premises"], task["input"]["premises_symbolic"]):
        print(f"  [{sym}] {nl}")
    print(f"Conclusion: [{task['input']['conclusion_symbolic']}] {task['input']['conclusion']}")
    print(f"Expected: {task['expected_output']}")
    if task["counter_example"]:
        print(f"Counter-example: {task['counter_example']}")
