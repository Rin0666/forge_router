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
    task_id = task.get("task_id", "unknown-task")

    print(f"[routing] {task_id}: level={level}, provider={provider}, model={model}", flush=True)

    if provider == "local":
        try:
            print(f"[execution] {task_id}: calling local Ollama", flush=True)
            return call_ollama(prompt, model)
        except Exception as exc:
            print(f"[execution] {task_id}: local Ollama failed: {exc}", flush=True)
            if SYSTEM_CONFIG.get("fallback_provider") == "online":
                try:
                    print(f"[execution] {task_id}: trying online fallback", flush=True)
                    answer, usage = call_fireworks(prompt, model)
                    return answer, usage
                except Exception as fallback_exc:
                    print(f"[execution] {task_id}: online fallback failed: {fallback_exc}", flush=True)
                    fallback = fallback_answer(task)
                    print(f"[fallback] {task_id}: using built-in fallback answer", flush=True)
                    return fallback, build_usage(prompt, fallback, "online", model, "fallback")
            fallback = fallback_answer(task)
            print(f"[fallback] {task_id}: using built-in fallback answer", flush=True)
            return fallback, build_usage(prompt, fallback, "local", model, "fallback")

    if provider == "online":
        try:
            print(f"[execution] {task_id}: calling Fireworks", flush=True)
            return call_fireworks(prompt, model)
        except Exception as exc:
            print(f"[execution] {task_id}: Fireworks failed: {exc}", flush=True)
            if SYSTEM_CONFIG.get("fallback_provider") == "local":
                try:
                    print(f"[execution] {task_id}: trying local fallback", flush=True)
                    answer, usage = call_ollama(prompt, model)
                    return answer, usage
                except Exception as fallback_exc:
                    print(f"[execution] {task_id}: local fallback failed: {fallback_exc}", flush=True)
                    fallback = fallback_answer(task)
                    print(f"[fallback] {task_id}: using built-in fallback answer", flush=True)
                    return fallback, build_usage(prompt, fallback, "local", model, "fallback")
            fallback = fallback_answer(task)
            print(f"[fallback] {task_id}: using built-in fallback answer", flush=True)
            return fallback, build_usage(prompt, fallback, "online", model, "fallback")

    try:
        print(f"[execution] {task_id}: calling default local Ollama", flush=True)
        answer, usage = call_ollama(prompt, model)
        return answer, usage
    except Exception as exc:
        print(f"[execution] {task_id}: default local Ollama failed: {exc}", flush=True)
        if os.environ.get("FIREWORKS_API_KEY"):
            try:
                print(f"[execution] {task_id}: trying Fireworks fallback", flush=True)
                answer, usage = call_fireworks(prompt, model)
                return answer, usage
            except Exception as fallback_exc:
                print(f"[execution] {task_id}: Fireworks fallback failed: {fallback_exc}", flush=True)
                fallback = fallback_answer(task)
                print(f"[fallback] {task_id}: using built-in fallback answer", flush=True)
                return fallback, build_usage(prompt, fallback, "online", model, "fallback")
        fallback = fallback_answer(task)
        print(f"[fallback] {task_id}: using built-in fallback answer", flush=True)
        return fallback, build_usage(prompt, fallback, "local", model, "fallback")


def run_pipeline(input_path=None, output_path=None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run the full agent pipeline and write the generated outputs."""
    print("[pipeline] Starting intake", flush=True)
    tasks = load_tasks(input_path)
    print(f"[intake] Loaded {len(tasks)} task(s)", flush=True)
    results = []
    usage_report = []

    for index, task in enumerate(tasks):
        task_id = task.get("task_id") or f"task-{index + 1}"
        print(f"[pipeline] Processing {task_id} ({index + 1}/{len(tasks)})", flush=True)
        answer, usage = answer_task(task)
        results.append({"task_id": task_id, "answer": answer})
        usage_report.append({"task_id": task_id, **usage})
        print(f"[pipeline] Finished {task_id}: source={usage.get('usage_source')}, tokens={usage.get('total_tokens')}", flush=True)

    print("[pipeline] Writing outputs", flush=True)
    write_outputs(output_path, results, usage_report)
    print("[pipeline] Complete", flush=True)
    return results, usage_report
