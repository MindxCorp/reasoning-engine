import os
from pathlib import Path

BASE_DIR = str(Path(__file__).resolve().parent.parent)
OUTPUT_FILE = "file_manifest.txt"
INCLUDE_EXTENSIONS = {".py", ".json"}
EXCLUDE_DIRS = {"__pycache__", ".git", "archive", "venv", ".venv", "node_modules"}


def list_project_files(base_dir, extensions):
    collected = []
    for root, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in sorted(dirs) if d not in EXCLUDE_DIRS]
        for file in sorted(files):
            ext = os.path.splitext(file)[-1]
            if ext in extensions:
                rel_path = os.path.relpath(os.path.join(root, file), base_dir)
                collected.append(rel_path)
    return sorted(collected)


if __name__ == "__main__":
    files = list_project_files(BASE_DIR, INCLUDE_EXTENSIONS)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for path in files:
            print(path)
            f.write(path + "\n")

    print(f"\n✅ Saved file list to {OUTPUT_FILE}")
