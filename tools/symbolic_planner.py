# tools/symbolic_planner.py

def plan(goal: str, facts: list = [], constraints: list = []) -> dict:
    # === Simple rule-based planner ===
    rules = [
        {"action": "boil_water", "preconditions": ["have_pot", "have_water", "stove_on"], "adds": ["boiled_water"]},
        {"action": "make_tea", "preconditions": ["boiled_water", "have_teabag"], "adds": ["have_tea"]},
        {"action": "turn_on_stove", "preconditions": [], "adds": ["stove_on"]},
        {"action": "fetch_pot", "preconditions": [], "adds": ["have_pot"]},
        {"action": "fetch_water", "preconditions": [], "adds": ["have_water"]},
        {"action": "fetch_teabag", "preconditions": [], "adds": ["have_teabag"]},
    ]

    world = set(facts)
    plan = []
    visited = set()

    def satisfies(goal_predicate):
        return goal_predicate in world

    def apply_rule(rule):
        if all(p in world for p in rule["preconditions"]):
            for effect in rule["adds"]:
                world.add(effect)
            plan.append(rule["action"])
            return True
        return False

    def find_plan_for(goal_predicate):
        if goal_predicate in world:
            return True

        for rule in rules:
            if goal_predicate in rule["adds"] and rule["action"] not in visited:
                visited.add(rule["action"])
                for pre in rule["preconditions"]:
                    if not find_plan_for(pre):
                        break
                else:
                    apply_rule(rule)
                    return True
        return False

    success = find_plan_for(goal)

    return {
        "goal": goal,
        "initial_facts": facts,
        "constraints": constraints,
        "success": success,
        "plan": plan if success else [],
        "message": "✅ Plan found." if success else "❌ No plan found with current rules and facts."
    }
