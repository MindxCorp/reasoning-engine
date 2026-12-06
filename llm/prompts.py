# llm/prompts.py

def get_prompt_for_role(role, task):
    program = task["program"]
    reasoning = task["reasoning_type"]

    if reasoning == "deduction":
        return f"""You are a logical reasoning engine.
Task: Deduction
Program:
{program}

Input: {task['input']}

Step through your reasoning and produce the correct output.
Return your reasoning steps, then clearly state:
Final Answer: <your_output>
"""

    elif reasoning == "abduction":
        return f"""You are a reasoning engine using abduction (reasoning from effect to cause).
Task: Abduction
Program:
{program}

Expected Output: {task['output']}

Infer what input would have caused this output. List your hypothesis steps.
Final Answer: <your_input>
"""

    elif reasoning == "induction":
        example_lines = "\n".join([f"{ex['i']} → {ex['o']}" for ex in task["examples"]])
        return f"""You are an inductive reasoning engine.
Task: Induction
Given these input-output examples:
{example_lines}

Infer the underlying function and describe it step-by-step.
Final Answer: <your_function_description or pseudocode>
"""

    return "Error: Unknown task type."
