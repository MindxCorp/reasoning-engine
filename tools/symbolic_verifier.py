# tools/symbolic_verifier.py
"""
Symbolic Logic Verifier Tool using SymPy
Deterministically validates whether a propositional conclusion strictly follows from a set of premises.
Provides mathematical certainty (UNSAT check on KB ∧ ¬Conclusion) and extracts counter-models for fallacies.
"""

from typing import List, Dict, Any, Union
import re
from sympy import symbols, Symbol
from sympy.logic.boolalg import And, Or, Not, Implies, Equivalent, Boolean
from sympy.logic.inference import satisfiable


def parse_symbolic_expression(expr_str: str) -> Boolean:
    """
    Parses a symbolic string like 'P -> Q', 'P & ~Q', 'P | R', 'P <-> Q' into a SymPy boolean expression.
    """
    s = expr_str.strip()
    # Normalize operators
    s = s.replace("→", " >> ").replace("->", " >> ")
    s = s.replace("↔", " == ").replace("<->", " == ")
    s = s.replace("¬", " ~ ").replace("!", " ~ ")
    s = s.replace("∧", " & ").replace("&&", " & ")
    s = s.replace("∨", " | ").replace("||", " | ")

    # Find all symbol names (single capital letters or identifiers)
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", s)
    local_dict = {name: Symbol(name) for name in tokens}

    # Custom parsing using sympy's sympify or eval with safe local dict
    from sympy.core.sympify import sympify
    # In SymPy, >> is Implies, & is And, | is Or, ~ is Not
    return sympify(s, locals=local_dict)


def verify_argument(premises: List[Union[str, Boolean]], conclusion: Union[str, Boolean]) -> Dict[str, Any]:
    """
    Mathematically verifies whether conclusion follows from premises.
    Argument is valid iff (Premise_1 ∧ Premise_2 ∧ ... ∧ Premise_N) ⟹ Conclusion is a tautology.
    This holds iff (Premise_1 ∧ ... ∧ Premise_N ∧ ¬Conclusion) is UNSATISFIABLE.
    """
    try:
        # Convert all premises to SymPy Booleans
        sympy_premises = []
        for p in premises:
            if isinstance(p, str):
                sympy_premises.append(parse_symbolic_expression(p))
            else:
                sympy_premises.append(p)

        if isinstance(conclusion, str):
            sympy_conclusion = parse_symbolic_expression(conclusion)
        else:
            sympy_conclusion = conclusion

        kb = And(*sympy_premises) if sympy_premises else True
        negated_claim = And(kb, Not(sympy_conclusion))

        # Check satisfiability of (KB ∧ ¬Conclusion)
        counter_model = satisfiable(negated_claim)

        if counter_model is False:
            return {
                "valid": True,
                "verdict": "VALID",
                "counter_example": None,
                "message": "The argument is mathematically valid. The conclusion follows necessarily from the premises."
            }
        else:
            # Format counter-example nicely
            formatted_counter = {str(k): bool(v) for k, v in counter_model.items()}
            return {
                "valid": False,
                "verdict": "INVALID",
                "counter_example": formatted_counter,
                "message": f"The argument is invalid (fallacy). Counter-example truth assignment: {formatted_counter}"
            }

    except Exception as e:
        return {
            "valid": False,
            "verdict": "ERROR",
            "counter_example": None,
            "message": f"Verification error: {str(e)}"
        }


def check_logic(premises: list, conclusion: str) -> dict:
    """Tool wrapper entry point for agent tool calls."""
    return verify_argument(premises, conclusion)


if __name__ == "__main__":
    # Test MP
    res1 = verify_argument(["P -> Q", "P"], "Q")
    print("Modus Ponens:", res1)

    # Test Fallacy
    res2 = verify_argument(["P -> Q", "Q"], "P")
    print("Affirming Consequent:", res2)

    # Test Chained
    res3 = verify_argument(["P -> Q", "Q -> R", "R -> S", "P"], "S")
    print("Chained 4-step:", res3)
