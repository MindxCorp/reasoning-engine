# tools/dag_explorer.py
import networkx as nx

# Create an in-memory DAG (later we can persist this or load from DB)
G = nx.DiGraph()

# Sample seed relationships
G.add_edge("rain", "wet ground")
G.add_edge("wet ground", "slipping")
G.add_edge("sun", "evaporation")
G.add_edge("evaporation", "dry ground")

def query_dag(entity: str, question: str = "effects"):
    if question.lower() in ["effects", "causes", "forward"]:
        if entity not in G:
            return f"'{entity}' not found in DAG."
        effects = list(nx.descendants(G, entity))
        return {
            "type": "causal_effects",
            "from": entity,
            "effects": effects
        }

    elif question.lower() in ["caused_by", "causes_of", "backward"]:
        if entity not in G:
            return f"'{entity}' not found in DAG."
        causes = list(nx.ancestors(G, entity))
        return {
            "type": "causal_causes",
            "to": entity,
            "caused_by": causes
        }

    return "Unknown query type. Use 'effects' or 'caused_by'."
