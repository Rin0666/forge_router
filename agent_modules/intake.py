"""Intake module.

Pipeline stage: Input / intake

This module finds the input task file and loads tasks into memory so the rest of the agent can process them.
"""

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
INPUT_PATHS = [Path("/input/tasks.json"), ROOT / "input" / "tasks.json"]


def find_input_path() -> Path:
    """Return the first existing task input file path."""
    for path in INPUT_PATHS:
        if path.exists():
            return path
    return ROOT / "input" / "tasks.json"


def load_tasks(input_path: Path | None = None) -> list[dict[str, Any]]:
    """Load tasks from JSON. Returns an empty list if no file exists."""
    path = input_path or find_input_path()
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, list) else []
