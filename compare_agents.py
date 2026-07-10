import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
TRACK1_OUTPUT = ROOT / "output"
CONTROL_OUTPUT = ROOT / "test" / "output"
PROMPT_OUTPUT = ROOT / "prompt_optimized_output"
REPORT_PATH = ROOT / "comparison_report.json"


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def summary_for(agent_name: str, results_path: Path, usage_path: Path) -> dict[str, Any]:
    results = load_json(results_path)
    usage = load_json(usage_path)
    return {
        "agent": agent_name,
        "task_count": len(results),
        "categories": sorted({item.get("category") for item in results if item.get("category")}),
        "total_tokens": sum(item.get("total_tokens", 0) for item in usage),
        "total_estimated_cost": round(sum(item.get("estimated_credits", 0.0) for item in usage), 6),
    }


def build_report() -> dict[str, Any]:
    report = {
        "track1": summary_for("track1", TRACK1_OUTPUT / "results.json", TRACK1_OUTPUT / "usage.json"),
        "control_agent": summary_for("control-agent", CONTROL_OUTPUT / "results.json", CONTROL_OUTPUT / "usage.json"),
        "prompt_optimized_agent": summary_for("prompt-optimized-agent", PROMPT_OUTPUT / "results.json", PROMPT_OUTPUT / "usage.json"),
    }
    with REPORT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    return report


if __name__ == "__main__":
    print(json.dumps(build_report(), indent=2))
