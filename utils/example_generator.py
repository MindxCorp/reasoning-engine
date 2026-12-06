# utils/example_generator.py
import ast

def safely_eval_program(program_str):
    """Compile and safely evaluate a program definition string."""
    local_env = {}
    try:
        exec(program_str, {}, local_env)
        func = next(val for val in local_env.values() if callable(val))
        return func
    except Exception:
        return None

def generate_synthetic_examples(program_str, input_range=(1, 6)):
    func = safely_eval_program(program_str)
    if not func:
        return []

    examples = []
    for i in range(*input_range):
        try:
            result = func(i)
            examples.append({"input": i, "output": result})
        except Exception:
            continue
    return examples
