# utils/type_utils.py

from typing import Any, Dict

def ensure_dict_recursive(obj: Any, label="root") -> Dict[str, Any]:
    if not isinstance(obj, dict):
        raise TypeError(f"[type_utils] Expected dict at {label}, got {type(obj).__name__}")
    
    result = {}
    for k, v in obj.items():
        key = str(k)
        if isinstance(v, dict):
            result[key] = ensure_dict_recursive(v, label=key)
        else:
            result[key] = v
    return result
