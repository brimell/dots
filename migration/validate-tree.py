#!/usr/bin/env python3
"""Repository format checks; does not deploy or claim compositor verification.
Requires Python 3.11+, json5 and luac. Run in an isolated Python environment.
"""
import ast
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
import json5
root = Path(__file__).resolve().parents[1]
errors = []
counts = {}
for path in sorted(root.rglob("*")):
    if not path.is_file() or any(p in {".git", ".venv", "__pycache__"} for p in path.parts):
        continue
    suffix = path.suffix
    try:
        if suffix == ".toml":
            tomllib.loads(path.read_text())
        elif suffix in {".json", ".jsonc"}:
            # JSONC includes upstream templates with unexpanded placeholders.
            text = path.read_text()
            if suffix == ".json": json.loads(text)
            else: json5.loads(text)
        elif suffix == ".py":
            ast.parse(path.read_text(), filename=str(path))
        elif suffix == ".lua":
            subprocess.run(["luac", "-p", str(path)], check=True, capture_output=True)
        elif suffix == ".sh":
            subprocess.run(["bash", "-n", str(path)], check=True, capture_output=True)
        else: continue
        counts[suffix] = counts.get(suffix, 0) + 1
    except Exception as exc:
        detail = getattr(exc, "stderr", b"")
        errors.append(f"{path.relative_to(root)}: {exc} {detail!r}")
print("Checked:", counts)
for error in errors: print(error, file=sys.stderr)
print(f"{len(errors)} format failures")
sys.exit(bool(errors))
