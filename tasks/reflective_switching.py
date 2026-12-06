def generate_reflective_switching_task(domain):
    return {
        "program": "def f(x): return x",
        "input": 1,
        "expected_output": 1,
        "examples": [{"input": 1, "output": 1}],
        "description": "A hybrid reasoning task combining: reflective_switching in {domain}.",
        "reasoning_type": "reflective_switching",
        "reasoning_subtype": "hybrid",
        "domain": domain
    }