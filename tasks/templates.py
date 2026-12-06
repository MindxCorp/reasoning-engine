# tasks/templates.py

def get_deduction_template():
    return {
        "example_prompt": "Use deductive reasoning to arrive at a conclusion from logical premises.",
        "logic_pattern": "syllogism",
        "input_structure": {
            "premises": [
                "All X lead to Y.",
                "Z is an instance of X."
            ],
            "question": "What can we conclude about Z?"
        },
        "domain_placeholders": ["X", "Y", "Z"],
        "seed_question": "Given the premises, what can we logically conclude about Z?"
    }

def get_abduction_template():
    return {
        "example_prompt": "Use abductive reasoning to infer the most likely cause of an observation.",
        "logic_pattern": "inference to the best explanation",
        "input_structure": {
            "observation": "We observed Y happening.",
            "known_facts": ["X could cause Y.", "Z might also cause Y."],
            "question": "What is the most likely cause of Y?"
        },
        "domain_placeholders": ["X", "Y", "Z"],
        "seed_question": "Based on what we know, what likely caused Y?"
    }

def get_analogical_template():
    return {
        "example_prompt": "Use analogical reasoning to complete the structure of a conceptual relationship.",
        "logic_pattern": "relational mapping",
        "input_structure": {
            "analogy": "Just as X transforms into Y, Z...",
            "question": "Complete the analogy."
        },
        "domain_placeholders": ["X", "Y", "Z"],
        "seed_question": "What is the outcome or counterpart of Z?"
    }

def get_counterfactual_template():
    return {
        "example_prompt": "Use counterfactual reasoning to explore an alternate outcome.",
        "logic_pattern": "conditional negation",
        "input_structure": {
            "actual_scenario": "X caused Y.",
            "question": "What might have happened if X had not occurred?"
        },
        "domain_placeholders": ["X", "Y"],
        "seed_question": "How would the outcome change if the cause were removed?"
    }

def get_contrastive_template():
    return {
        "example_prompt": "Use contrastive reasoning to identify the key difference between two similar events.",
        "logic_pattern": "differential diagnosis",
        "input_structure": {
            "scenario_1": "Event A resulted in outcome X.",
            "scenario_2": "Event B resulted in outcome Y.",
            "question": "What is the key difference that caused the different outcomes?"
        },
        "domain_placeholders": ["A", "B", "X", "Y"],
        "seed_question": "What explains the outcome divergence?"
    }

def get_teleological_template():
    return {
        "example_prompt": "Use goal-directed reasoning to determine the best action to achieve an outcome.",
        "logic_pattern": "goal alignment",
        "input_structure": {
            "goal": "Achieve result Y.",
            "options": ["Option X", "Option Z", "Option W"],
            "question": "Which option best supports the goal?"
        },
        "domain_placeholders": ["X", "Y", "Z", "W"],
        "seed_question": "Which option should be chosen and why?"
    }

def get_philosophical_template():
    return {
        "example_prompt": "Apply philosophical deduction to abstract premises about values or ethics.",
        "logic_pattern": "normative syllogism",
        "input_structure": {
            "premises": [
                "All X are morally justified.",
                "Z is an example of X."
            ],
            "question": "Is Z morally justified?"
        },
        "domain_placeholders": ["X", "Z"],
        "seed_question": "What does this imply about Z’s moral status?"
    }
