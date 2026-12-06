# tools/tool_loader.py
import importlib
import json
from db.connect import get_connection  # you can centralize DB access

def fetch_tool(name):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM tool_registry WHERE name = %s AND active = 1", (name,))
        return cur.fetchone()

def call_tool_by_name(name, **kwargs):
    tool = fetch_tool(name)
    if not tool:
        raise Exception(f"[ToolLoader] Tool '{name}' not found or inactive.")

    module = importlib.import_module(tool["module_path"])
    func = getattr(module, tool["function_name"])
    return func(**kwargs)
