"""Intake module.

Pipeline stage: Input / intake

This module finds the input task file and loads tasks into memory so the rest of the agent can process them.
"""

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
INPUT_PATHS = [Path("/input/tasks.json"), ROOT / "input" / "tasks.json"]
FALLBACK_INPUT_PATH = ROOT / "input_test" / "tasks.json"


def find_input_path() -> Path:
    """Return the first existing task input file path."""
    for path in INPUT_PATHS:
        if path.exists():
            return path
    return FALLBACK_INPUT_PATH


def load_tasks(input_path: Path | None = None) -> list[dict[str, Any]]:
    """Load tasks from JSON, falling back to input_test/tasks.json when empty."""
    path = input_path or find_input_path()
    tasks = _read_tasks(path)
    if tasks:
        return tasks
    if path != FALLBACK_INPUT_PATH:
        return _read_tasks(FALLBACK_INPUT_PATH)
    return []


def _read_tasks(path: Path) -> list[dict[str, Any]]:
    """Read a task list from a JSON file."""
    if not path.exists() or path.stat().st_size == 0:
        return []
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []
