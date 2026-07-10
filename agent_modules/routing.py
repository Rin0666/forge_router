"""Routing module.

Pipeline stage: Routing / task analysis

This module classifies each task into a complexity level and chooses the provider/model path that should handle it.
"""

from typing import Any

from .config_loader import MODELS_CONFIG, SYSTEM_CONFIG


def classify_task(prompt: str) -> str:
    """Classify a prompt into small / medium / large based on keywords."""
    text = prompt.lower()
    if any(keyword in text for keyword in ["debug", "refactor", "architecture", "optimize", "plan", "repository", "multi-file", "complex", "reasoning", "sql", "api"]):
        return "large"
    if any(keyword in text for keyword in ["summarize", "translate", "grammar", "format", "explain", "json", "rename", "simple", "documentation"]):
        return "small"
    return "medium"


def build_prompt(task: dict[str, Any], level: str) -> str:
    """Create a prompt string for the selected complexity level."""
    from .config_loader import PROMPT_CONFIG

    prompt = task.get("prompt") or task.get("message") or ""
    system_prompt = PROMPT_CONFIG.get(level, PROMPT_CONFIG.get("medium", ""))
    return f"{system_prompt}\n\nTask: {prompt}\n\nAnswer directly."


def resolve_provider(level: str) -> str:
    """Resolve whether the task should use local, online, or automatic routing."""
    routing = MODELS_CONFIG.get(level, {})
    provider = routing.get("provider", SYSTEM_CONFIG.get("default_provider", "local"))
    mode = SYSTEM_CONFIG.get("mode", "local")
    if mode == "local":
        return "local"
    if mode == "online":
        return "online"
    if provider == "local":
        return "local"
    if provider == "online":
        return "online"
    return "local"


def select_model(level: str, provider: str) -> str:
    """Select a concrete model name for the chosen provider."""
    routing = MODELS_CONFIG.get(level, {})
    if provider == "local":
        local_candidates = [routing.get("name"), "gemma4", "gemma3:4b"]
        return next((candidate for candidate in local_candidates if candidate), "gemma4")
    if provider == "online":
        online_candidates = [routing.get("name"), "accounts/fireworks/models/llama-v3p1-8b-instruct", "accounts/fireworks/models/llama-v3p1-70b-instruct"]
        return next((candidate for candidate in online_candidates if candidate), "accounts/fireworks/models/llama-v3p1-8b-instruct")
    return routing.get("name", "gemma4")
