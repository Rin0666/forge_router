import json
import re
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent
TRACK1_ROOT = ROOT.parent
CONFIG_DIR = TRACK1_ROOT / "config"
INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output"


def load_tasks() -> list[dict[str, Any]]:
    tasks_path = INPUT_DIR / "tasks.json"
    with tasks_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_runtime_config() -> tuple[str, str]:
    with (CONFIG_DIR / "models.json").open("r", encoding="utf-8") as handle:
        models_config = json.load(handle)
    with (CONFIG_DIR / "api_keys.json").open("r", encoding="utf-8") as handle:
        api_config = json.load(handle)

    model_config = models_config.get("small", {})
    model_name = model_config.get("name") or model_config.get("model") or "gemma4"
    base_url = api_config.get("ollama", {}).get("base_url", "http://localhost:11434")
    return base_url, model_name


def ensure_output_dir() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def count_tokens(text: str) -> int:
    return len(re.findall(r"\S+", text))


def call_ollama(prompt: str, model: str, base_url: str) -> str:
    response = requests.post(
        f"{base_url.rstrip('/')}/api/generate",
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("response", "").strip()


def run_tasks() -> None:
    ensure_output_dir()
    tasks = load_tasks()
    base_url, model_name = load_runtime_config()
    results: list[dict[str, Any]] = []
    usage: list[dict[str, Any]] = []

    for task in tasks:
        prompt = task.get("prompt", "")
        answer = call_ollama(prompt, model_name, base_url)
        prompt_tokens = count_tokens(prompt)
        completion_tokens = count_tokens(answer)
        results.append({
            "task_id": task.get("task_id"),
            "category": task.get("category"),
            "prompt": prompt,
            "answer": answer,
        })
        usage.append({
            "task_id": task.get("task_id"),
            "provider": "ollama",
            "model": model_name,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "estimated_credits": 0.0,
            "usage_source": "actual",
        })

    summary = {
        "agent": "control-agent",
        "task_count": len(tasks),
        "categories": sorted({task.get("category") for task in tasks}),
        "total_tokens": sum(item.get("total_tokens", 0) for item in usage),
        "total_estimated_cost": round(sum(item.get("estimated_credits", 0.0) for item in usage), 6),
    }

    with (OUTPUT_DIR / "results.json").open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    with (OUTPUT_DIR / "usage.json").open("w", encoding="utf-8") as handle:
        json.dump(usage, handle, indent=2)
    with (OUTPUT_DIR / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)


if __name__ == "__main__":
    run_tasks()
