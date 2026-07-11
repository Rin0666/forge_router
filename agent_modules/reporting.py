"""Reporting module.

Pipeline stage: Output / reporting

This module writes the main results file to the output folder.
"""

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATHS = [Path("/output/results.json"), ROOT / "output" / "results.json"]


def find_output_path() -> Path:
    """Return the first existing output path, or the default output location."""
    for path in OUTPUT_PATHS:
        if path.exists():
            return path
    return ROOT / "output" / "results.json"


def write_outputs(output_path: Path | None, results: list[dict[str, Any]], _usage_report: list[dict[str, Any]]) -> None:
    """Write the results JSON to disk."""
    path = output_path or find_output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[output] Output directory: {path.parent}", flush=True)

    with path.open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    print(f"[output] Wrote results: {path}", flush=True)
