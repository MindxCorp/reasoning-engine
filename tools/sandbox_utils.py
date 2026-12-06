# tools/sandbox_utils.py
import subprocess
import tempfile
import ast
import sys
from utils.config_loader import get_config

def is_safe_python_code(code: str) -> bool:
    config = get_config()
    blocked = set(config["sandbox"]["block_modules"])
    allowed = set(config["sandbox"]["allowed_builtins"])

    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                for name in node.names:
                    if name.name in blocked:
                        return False
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id not in allowed:
                    return False
        return True
    except Exception:
        return False

def run_python_script(program: str, input_val: str) -> tuple:
    config = get_config()
    timeout = config["sandbox"]["timeout_seconds"]

    try:
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as temp_script:
            temp_script.write(f"""
input_data = {repr(input_val)}
{program}

if 'f' in locals():
    print(f(input_data))
""")
            script_path = temp_script.name

        output = subprocess.check_output([sys.executable, script_path], timeout=timeout, text=True)
        return True, output.strip()
    except subprocess.CalledProcessError as e:
        return False, e.output.strip()
    except Exception as e:
        return False, str(e)
