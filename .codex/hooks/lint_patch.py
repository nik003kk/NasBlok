"""Run project linters on existing source files mentioned in a Codex patch."""

import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Move to): (.+)$", re.MULTILINE)


def source_paths(event):
    cwd = Path(event.get("cwd") or ROOT)
    patch = event["tool_input"]["command"]
    paths = set()
    for name in PATCH_PATH.findall(patch):
        path = (cwd / name).resolve()
        if path.is_relative_to(ROOT) and path.is_file():
            paths.add(path.relative_to(ROOT))
    return sorted(paths)


def lint(directory, executable, args, paths):
    if not paths:
        return None
    cwd = ROOT / directory
    if not (cwd / executable).is_file():
        return f"{directory}: manjka {executable}. Namesti odvisnosti po AGENTS.md."
    result = subprocess.run(
        [str(cwd / executable), *args, "--", *paths],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode:
        return f"{directory}:\n{result.stdout}{result.stderr}".strip()
    return None


def main():
    paths = source_paths(json.load(sys.stdin))
    frontend = [
        path.relative_to("frontend").as_posix()
        for path in paths
        if path.parts[0] == "frontend" and path.suffix in {".js", ".jsx", ".mjs"}
    ]
    backend = [
        path.relative_to("backend").as_posix()
        for path in paths
        if path.parts[0] == "backend" and path.suffix == ".py"
    ]
    try:
        problems = [
            lint("frontend", "node_modules/.bin/eslint", [], frontend),
            lint("backend", "venv/bin/ruff", ["check"], backend),
        ]
    except (OSError, subprocess.TimeoutExpired) as error:
        problems = [f"Samodejni lint se je prekinil: {error}"]
    message = "\n".join(problem for problem in problems if problem)
    if message:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": message,
        }}))


if __name__ == "__main__":
    main()
