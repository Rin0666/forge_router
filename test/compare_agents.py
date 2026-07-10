import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
TRACK1_OUTPUT = ROOT.parent / "output"
CONTROL_OUTPUT = ROOT / "output"
OUTPUT_PATH = ROOT / "comparison_report.json"


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def build_summary(results_path: Path, usage_path: Path, label: str) -> dict[str, Any]:
    results = load_json(results_path)
    usage = load_json(usage_path)
    return {
        "agent": label,
        "task_count": len(results),
        "categories": sorted({item.get("category") for item in results if item.get("category")}),
        "total_tokens": sum(item.get("total_tokens", item.get("estimated_tokens", 0)) for item in usage),
        "total_estimated_cost": round(sum(item.get("estimated_credits", item.get("estimated_cost", 0.0)) for item in usage), 6),
    }


def build_report() -> dict[str, Any]:
    track1_results = load_json(TRACK1_OUTPUT / "results.json")
    control_results = load_json(CONTROL_OUTPUT / "results.json")
    track1_usage = load_json(TRACK1_OUTPUT / "usage.json")
    control_usage = load_json(CONTROL_OUTPUT / "usage.json")

    summary_path = TRACK1_OUTPUT / "summary.json"
    track1_summary = load_json(summary_path) if summary_path.exists() else build_summary(TRACK1_OUTPUT / "results.json", TRACK1_OUTPUT / "usage.json", "track1")

    control_summary_path = CONTROL_OUTPUT / "summary.json"
    control_summary = load_json(control_summary_path) if control_summary_path.exists() else build_summary(CONTROL_OUTPUT / "results.json", CONTROL_OUTPUT / "usage.json", "control-agent")

    track1_total_tokens = sum(item.get("total_tokens", item.get("estimated_tokens", 0)) for item in track1_usage)
    control_total_tokens = sum(item.get("total_tokens", item.get("estimated_tokens", 0)) for item in control_usage)
    token_difference = control_total_tokens - track1_total_tokens
    token_ratio = round(control_total_tokens / track1_total_tokens, 3) if track1_total_tokens else None

    report = {
        "track1": {
            "task_count": len(track1_results),
            "summary": track1_summary,
            "total_tokens": track1_total_tokens,
            "total_estimated_cost": round(sum(item.get("estimated_credits", item.get("estimated_cost", 0.0)) for item in track1_usage), 6),
        },
        "control_agent": {
            "task_count": len(control_results),
            "summary": control_summary,
            "total_tokens": control_total_tokens,
            "total_estimated_cost": round(sum(item.get("estimated_credits", item.get("estimated_cost", 0.0)) for item in control_usage), 6),
        },
        "token_comparison": {
            "track1_total_tokens": track1_total_tokens,
            "control_total_tokens": control_total_tokens,
            "difference": token_difference,
            "control_vs_track1_ratio": token_ratio,
        },
    }

    with OUTPUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    return report


if __name__ == "__main__":
    report = build_report()
    print(json.dumps(report, indent=2))
