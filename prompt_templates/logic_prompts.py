def build_formal_logic_prompt(task):
    rule = task.get("rule", "Unknown Rule")
    premises = task.get("premises", [])
    conclusion = task.get("conclusion", "")
    subtype = task.get("reasoning_subtype", "")
    domain = task.get("domain", "general")

    tools_doc = """
🧠 You have access to formal logical reasoning tools.

- Apply standard rules like Modus Ponens, Modus Tollens, Hypothetical Syllogism, Disjunctive Syllogism, etc.
- Use symbolic transformations and evaluate if the conclusion follows logically.
"""

    # Format premises
    premises_text = "\n".join([f"Premise {i+1}: {p}" for i, p in enumerate(premises)])

    prompt = tools_doc + f"""

You are a formal logic engine trained to evaluate arguments using {rule}.

Domain: {domain}
Reasoning Type: formal_logic
Subtype: {subtype}

{premises_text}
Candidate Conclusion: {conclusion}

Determine whether the conclusion follows from the premises based on {rule}.
Explain your reasoning step-by-step using symbolic logic if appropriate.
At the end, respond with:
Answer: VALID or INVALID
"""

    return prompt
