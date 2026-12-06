import os
from pathlib import Path

BASE_TASK_DIR = str(Path(__file__).resolve().parent.parent / "tasks")


def resolve_generator_path(reasoning_type):
    """
    Returns the full path and module name for a reasoning generator.
    Handles standard and hybrid types.
    """
    if "-" in reasoning_type:
        # Hybrid types go in the hybrid subdirectory
        module_name = reasoning_type.replace("-", "_")
        subfolder = "hybrid"
    else:
        # Standard reasoning types
        module_name = reasoning_type
        subfolder = ""

    file_name = f"{module_name}.py"
    full_path = os.path.join(BASE_TASK_DIR, subfolder, file_name) if subfolder else os.path.join(BASE_TASK_DIR, file_name)

    return full_path, module_name
