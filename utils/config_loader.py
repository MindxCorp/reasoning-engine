# utils/config_loader.py
import json
import os

_config_cache = None

def get_config():
    global _config_cache
    if _config_cache is not None:
        return _config_cache

    config_path = os.path.join("config", "settings.json")
    try:
        with open(config_path, "r") as f:
            _config_cache = json.load(f)
        return _config_cache
    except Exception as e:
        raise RuntimeError(f"Failed to load config from {config_path}: {e}")
