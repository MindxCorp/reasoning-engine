import os
import importlib.util
from utils.reasoning_type_resolver import resolve_generator_path
from utils.generator_builder import create_hybrid_generator, register_generator_in_db
from db.connect import get_connection

def load_or_create_generator(reasoning_type):
    path, module_name = resolve_generator_path(reasoning_type)

    # 1. Create file if missing
    if not os.path.exists(path):
        print(f"[TeacherAgent] 🛠 Creating new generator: {reasoning_type}")
        create_hybrid_generator(reasoning_type, path)
        register_generator_in_db(reasoning_type, path)

    # 2. Load the module safely
    try:
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot create import spec for {reasoning_type} at {path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, f"generate_{module_name}_task", None)

    except Exception as e:
        print(f"[TeacherAgent] ❌ Failed to load generator module for {reasoning_type}: {e}")
        return None
