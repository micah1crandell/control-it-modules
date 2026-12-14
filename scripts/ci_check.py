#!/usr/bin/env python3
"""Bounded contributor checks; protocol and hardware coverage is tracked separately."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-((?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$")

def main():
    node = shutil.which("node")
    if not node:
        print("node is required for syntax checks", file=sys.stderr)
        return 1
    seen = set()
    errors = []
    for path in sorted((ROOT / "modules").glob("*.json")):
        try:
            raw = path.read_bytes()
            if len(raw) > 1_048_576:
                raise ValueError("module exceeds 1 MiB")
            module = json.loads(raw)
            mid = module.get("id", "")
            if not isinstance(mid, str) or not re.fullmatch(r"[a-z0-9_-]+", mid) or mid != path.stem or mid in seen:
                raise ValueError("invalid, duplicate, or mismatched module ID")
            seen.add(mid)
            if not isinstance(module.get("version"), str) or not SEMVER.fullmatch(module["version"]):
                raise ValueError("invalid semantic version")
            if not isinstance(module.get("name"), str) or not module["name"].strip():
                raise ValueError("missing module name")
            actions = module.get("actions")
            if not isinstance(actions, list):
                raise ValueError("actions must be a list")
            ids = [item.get("id") for item in actions if isinstance(item, dict)]
            if len(ids) != len(actions) or any(not isinstance(a, str) or not a.strip() for a in ids) or len(set(ids)) != len(ids):
                raise ValueError("empty or duplicate action ID")
            script = module.get("driverScript", "")
            if not isinstance(script, str) or len(script.encode()) > 524_288:
                raise ValueError("invalid or oversized driver script")
            if script:
                with tempfile.NamedTemporaryFile(mode="w", suffix=".js", encoding="utf-8") as file:
                    file.write(script)
                    file.flush()
                    result = subprocess.run([node, "--check", file.name], capture_output=True, text=True, timeout=10)
                    if result.returncode:
                        raise ValueError("JavaScript syntax error: " + result.stderr.strip())
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            errors.append(f"{path.name}: {error}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(seen)} modules. Running OBS mock smoke test.")
    result = subprocess.run([sys.executable, str(ROOT / "scripts/test_module.py"), str(ROOT / "modules/obs_studio.json")], timeout=15)
    return result.returncode

if __name__ == "__main__":
    sys.exit(main())
