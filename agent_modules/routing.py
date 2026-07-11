"""Routing module.

Pipeline stage: Routing / task analysis

This module prepares prompts, normalizes local analysis output, and chooses the
provider/model path that should handle each task.
"""

import json
import re
from typing import Any

from .config_loader import MODELS_CONFIG, SYSTEM_CONFIG


LOCAL_DEFAULT_MODEL = "gemma4:e4b"
ONLINE_DEFAULT_MODEL = "accounts/fireworks/models/minimax-m1"
LOCAL_ANSWER_THRESHOLD = float(SYSTEM_CONFIG.get("local_answer_threshold", 0.72))


def task_text(task: dict[str, Any]) -> str:
    """Return the natural-language prompt from a task object."""
    return task.get("prompt") or task.get("message") or ""


def classify_task(prompt: str) -> str:
    """Classify a prompt into small / medium / large based on keywords."""
    text = prompt.lower()
    if any(keyword in text for keyword in ["debug", "refactor", "architecture", "optimize", "plan", "repository", "multi-file", "complex", "reasoning", "sql", "api", "generate", "function"]):
        return "large"
    if any(keyword in text for keyword in ["summarize", "summarise", "translate", "grammar", "format", "explain", "json", "rename", "simple", "documentation", "classify", "extract"]):
        return "small"
    return "medium"


def optimize_prompt(prompt: str) -> str:
    """Compact a prompt without changing the requested work."""
    return re.sub(r"\s+", " ", prompt).strip()


def estimate_complexity(prompt: str, category: str = "") -> str:
    """Estimate complexity from the prompt and optional category metadata."""
    return classify_task(f"{category} {prompt}")


def estimate_local_answerability(prompt: str, complexity: str, category: str = "") -> tuple[bool, float, str]:
    """Heuristically estimate whether the local model can answer accurately."""
    text = f"{category} {prompt}".lower()
    high_confidence = [
        "sentiment",
        "summarise",
        "summarize",
        "extract",
        "one sentence",
        "percentage",
        "average speed",
        "area",
        "perimeter",
        "probability",
        "explain what",
        "difference between",
    ]
    needs_online = [
        "latest",
        "current",
        "today",
        "after 2024",
        "real-time",
        "web",
        "news",
        "stock",
        "price",
        "legal",
        "medical",
        "multi-file",
        "production architecture",
    ]
    if any(term in text for term in needs_online):
        return False, 0.35, "Prompt may require current, high-stakes, or broad external knowledge."
    if complexity == "small" or any(term in text for term in high_confidence):
        return True, 0.86, "Prompt is bounded and suitable for local execution."
    if complexity == "medium":
        return True, 0.74, "Prompt is moderately bounded and likely safe for local execution."
    return False, 0.58, "Prompt appears complex enough to route online."


def heuristic_decision(task: dict[str, Any], source: str = "heuristic") -> dict[str, Any]:
    """Create a routing decision without an LLM analysis result."""
    prompt = task_text(task)
    optimized = optimize_prompt(prompt)
    category = task.get("category") or "general"
    complexity = estimate_complexity(optimized, category)
    can_local, confidence, reason = estimate_local_answerability(optimized, complexity, category)
    return {
        "optimized_prompt": optimized,
        "category": category,
        "complexity": complexity,
        "can_local_answer": can_local,
        "local_confidence": confidence,
        "reason": reason,
        "analysis_source": source,
    }


def build_analysis_prompt(task: dict[str, Any]) -> str:
    """Ask the local model to compact and classify a task as strict JSON."""
    prompt = task_text(task)
    category = task.get("category", "")
    return (
        "Analyze this task for a routing agent. Return only valid JSON with keys: "
        "optimized_prompt, category, complexity, can_local_answer, local_confidence, reason. "
        "Complexity must be one of small, medium, large. local_confidence must be 0.0 to 1.0. "
        "optimized_prompt must preserve all necessary facts while using fewer words when possible. "
        "can_local_answer should be true only if a local Gemma model can answer accurately without current web data.\n\n"
        f"Category: {category}\nTask: {prompt}"
    )


def parse_analysis(raw_text: str, task: dict[str, Any]) -> dict[str, Any]:
    """Parse local model JSON analysis, falling back to heuristics on malformed output."""
    match = re.search(r"\{.*\}", raw_text, flags=re.DOTALL)
    if not match:
        return heuristic_decision(task, "heuristic_after_unparseable_local_analysis")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return heuristic_decision(task, "heuristic_after_invalid_local_analysis")

    fallback = heuristic_decision(task, "local_analysis")
    optimized = optimize_prompt(str(data.get("optimized_prompt") or fallback["optimized_prompt"]))
    complexity = str(data.get("complexity") or fallback["complexity"]).lower()
    if complexity not in {"small", "medium", "large"}:
        complexity = fallback["complexity"]
    confidence = data.get("local_confidence", fallback["local_confidence"])
    try:
        confidence = max(0.0, min(1.0, float(confidence)))
    except (TypeError, ValueError):
        confidence = fallback["local_confidence"]
    raw_can_local = data.get("can_local_answer", fallback["can_local_answer"])
    if isinstance(raw_can_local, str):
        can_local = raw_can_local.strip().lower() in {"true", "yes", "1"}
    else:
        can_local = bool(raw_can_local)
    can_local = can_local and confidence >= LOCAL_ANSWER_THRESHOLD
    return {
        "optimized_prompt": optimized,
        "category": str(data.get("category") or fallback["category"]),
        "complexity": complexity,
        "can_local_answer": can_local,
        "local_confidence": confidence,
        "reason": str(data.get("reason") or fallback["reason"]),
        "analysis_source": "local_llm",
    }


def build_prompt(task: dict[str, Any], decision: dict[str, Any]) -> str:
    """Create a prompt string for the selected route."""
    from .config_loader import PROMPT_CONFIG

    prompt = decision.get("optimized_prompt") or task_text(task)
    level = decision.get("complexity", "medium")
    system_prompt = PROMPT_CONFIG.get(level, PROMPT_CONFIG.get("medium", ""))
    return f"{system_prompt}\n\nTask: {prompt}\n\nAnswer directly."


def resolve_provider(decision: dict[str, Any]) -> str:
    """Resolve whether the task should use local, online, or automatic routing."""
    level = decision.get("complexity", "medium")
    routing = MODELS_CONFIG.get(level, {})
    provider = routing.get("provider", SYSTEM_CONFIG.get("default_provider", "local"))
    mode = SYSTEM_CONFIG.get("mode", "local")
    if mode == "local":
        return "local"
    if mode == "online":
        return "online"
    if mode == "auto":
        return "local" if decision.get("can_local_answer") else "online"
    if provider == "local":
        return "local"
    if provider == "online":
        return "online"
    return "local"


def select_model(level: str, provider: str) -> str:
    """Select a concrete model name for the chosen provider."""
    routing = MODELS_CONFIG.get(level, {})
    if provider == "local":
        local_candidates = [SYSTEM_CONFIG.get("local_model"), routing.get("name"), LOCAL_DEFAULT_MODEL]
        return next((candidate for candidate in local_candidates if candidate), LOCAL_DEFAULT_MODEL)
    if provider == "online":
        online_candidates = [SYSTEM_CONFIG.get("fireworks_model"), routing.get("online_name"), routing.get("name"), ONLINE_DEFAULT_MODEL]
        return next((candidate for candidate in online_candidates if candidate), ONLINE_DEFAULT_MODEL)
    return routing.get("name", LOCAL_DEFAULT_MODEL)
