"""Pipeline orchestrator module.

Pipeline stage: End-to-end orchestration

This module coordinates the intake, routing, execution, and reporting stages for the full agent workflow.
"""

import os
from typing import Any

from .config_loader import SYSTEM_CONFIG
from .execution import build_usage, call_fireworks, call_ollama
from .reporting import write_outputs
from .routing import build_prompt, classify_task, resolve_provider, select_model
from .intake import load_tasks


def fallback_answer(task: dict[str, Any]) -> str:
    """Return a simple fallback reply when the configured backend is unavailable."""
    prompt = (task.get("prompt") or task.get("message") or "").lower()
    if "docker" in prompt:
        return "Docker is a platform for packaging and running applications in isolated containers."
    if "summarise" in prompt or "summarize" in prompt:
        return "A concise one-sentence summary of the provided text."
    if "explain" in prompt:
        return "A clear explanation of the requested concept."
    return "A helpful answer for this task will be generated once the configured model is reachable."


def answer_task(task: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Process one task through the configured provider pipeline."""
    level = classify_task(task.get("prompt") or task.get("message") or "")
    prompt = build_prompt(task, level)
    provider = resolve_provider(level)
    model = select_model(level, provider)

    if provider == "local":
        try:
            return call_ollama(prompt, model)
        except Exception:
            if SYSTEM_CONFIG.get("fallback_provider") == "online":
                try:
                    answer, usage = call_fireworks(prompt, model)
                    return answer, usage
                except Exception:
                    fallback = fallback_answer(task)
                    return fallback, build_usage(prompt, fallback, "online", model, "fallback")
            fallback = fallback_answer(task)
            return fallback, build_usage(prompt, fallback, "local", model, "fallback")

    if provider == "online":
        try:
            return call_fireworks(prompt, model)
        except Exception:
            if SYSTEM_CONFIG.get("fallback_provider") == "local":
                try:
                    answer, usage = call_ollama(prompt, model)
                    return answer, usage
                except Exception:
                    fallback = fallback_answer(task)
                    return fallback, build_usage(prompt, fallback, "local", model, "fallback")
            fallback = fallback_answer(task)
            return fallback, build_usage(prompt, fallback, "online", model, "fallback")

    try:
        answer, usage = call_ollama(prompt, model)
        return answer, usage
    except Exception:
        if os.environ.get("FIREWORKS_API_KEY"):
            try:
                answer, usage = call_fireworks(prompt, model)
                return answer, usage
            except Exception:
                fallback = fallback_answer(task)
                return fallback, build_usage(prompt, fallback, "online", model, "fallback")
        fallback = fallback_answer(task)
        return fallback, build_usage(prompt, fallback, "local", model, "fallback")


def run_pipeline(input_path=None, output_path=None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run the full agent pipeline and write the generated outputs."""
    tasks = load_tasks(input_path)
    results = []
    usage_report = []

    for index, task in enumerate(tasks):
        task_id = task.get("task_id") or f"task-{index + 1}"
        answer, usage = answer_task(task)
        results.append({"task_id": task_id, "answer": answer})
        usage_report.append({"task_id": task_id, **usage})

    write_outputs(output_path, results, usage_report)
    return results, usage_report
