"""Reporting module.

Pipeline stage: Output / reporting

This module writes the main results file and the per-task usage report to the output folder.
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


def write_outputs(output_path: Path | None, results: list[dict[str, Any]], usage_report: list[dict[str, Any]]) -> None:
    """Write the results JSON, per-task usage JSON, and a summary usage JSON to disk."""
    path = output_path or find_output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[output] Output directory: {path.parent}", flush=True)

    with path.open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    print(f"[output] Wrote results: {path}", flush=True)

    usage_path = path.parent / "usage.json"
    with usage_path.open("w", encoding="utf-8") as handle:
        json.dump(usage_report, handle, indent=2)
    print(f"[output] Wrote usage: {usage_path}", flush=True)

    total_prompt_tokens = sum(item.get("prompt_tokens", 0) for item in usage_report)
    total_completion_tokens = sum(item.get("completion_tokens", 0) for item in usage_report)
    total_tokens = sum(item.get("total_tokens", 0) for item in usage_report)
    summary = {
        "total_tasks": len(usage_report),
        "total_prompt_tokens": total_prompt_tokens,
        "total_completion_tokens": total_completion_tokens,
        "total_tokens": total_tokens,
        "estimated_total_credits": round(sum(item.get("estimated_credits", 0.0) for item in usage_report), 4),
        "note": "Token counts are estimated from text length and are not the exact provider-reported counts.",
        "providers": {},
    }
    for item in usage_report:
        provider = item.get("provider", "unknown")
        summary["providers"][provider] = summary["providers"].get(provider, 0) + 1

    summary_path = path.parent / "summary.json"
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(f"[output] Wrote summary: {summary_path}", flush=True)
