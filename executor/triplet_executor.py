import ast
import json
import subprocess
import tempfile
import sys
from typing import Tuple, Union

SAFE_BUILTINS = {"abs", "all", "any", "bool", "dict", "float", "int", "len", "list", "max", "min", "range", "str", "sum"}
BLOCKED_MODULES = {"os", "sys", "shutil", "subprocess"}

def is_safe_code(code: str) -> bool:
    try:
        parsed = ast.parse(code)
        for node in ast.walk(parsed):
            if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                for name in node.names:
                    if name.name in BLOCKED_MODULES:
                        return False
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id not in SAFE_BUILTINS:
                    return False
        return True
    except Exception:
        return False

def run_code(code: str, input_data: str, timeout: float = 2.0) -> Tuple[bool, Union[str, Exception]]:
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as temp_script:
            script = f"""
input_data = {repr(input_data)}
{code}

if 'f' in locals():
    result = f(input_data)
    print(result)
"""
            temp_script.write(script)
            script_path = temp_script.name

        output = subprocess.check_output([sys.executable, script_path], timeout=timeout, text=True)
        return True, output.strip()
    except subprocess.CalledProcessError as e:
        return False, e.output.strip()
    except Exception as e:
        return False, str(e)

def validate_triplet(reasoning_type: str, p: str, i: str = None, o: str = None) -> Tuple[bool, str, str]:
    if not is_safe_code(p):
        return False, "Unsafe code detected", ""

    if reasoning_type == "deduction":
        success, result = run_code(p, i)
        if success and str(result) == str(o):
            return True, "Deduction passed", result
        return False, "Deduction failed", result

    elif reasoning_type == "abduction":
        success, result = run_code(p, i)
        if success and str(result) == str(o):
            return True, "Abduction passed", result
        return False, "Abduction failed", result

    elif reasoning_type == "induction":
        # For now, test induction by checking that all (i_n, o_n) pairs match using the same program p
        try:
            examples = json.loads(i)  # expecting i as json: [{"i": "input", "o": "output"}, ...]
            for pair in examples:
                success, result = run_code(p, pair["i"])
                if not success or str(result) != str(pair["o"]):
                    return False, f"Induction failed on input {pair['i']}", result
            return True, "Induction passed", ""
        except Exception as e:
            return False, f"Induction validation error: {e}", ""

    return False, "Unknown reasoning type", ""

# Example usage:
if __name__ == "__main__":
    # Deduction
    prog = "def f(x): return x * 2"
    ok, msg, result = validate_triplet("deduction", prog, i="3", o="6")
    print("[Deduction]", ok, msg, result)

    # Abduction (same form, just differently reasoned)
    ok, msg, result = validate_triplet("abduction", prog, i="3", o="6")
    print("[Abduction]", ok, msg, result)

    # Induction
    induction_data = json.dumps([
        {"i": "2", "o": "4"},
        {"i": "5", "o": "10"},
        {"i": "7", "o": "14"}
    ])
    ok, msg, result = validate_triplet("induction", prog, i=induction_data)
    print("[Induction]", ok, msg, result)
