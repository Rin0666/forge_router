"""Execution module.

Pipeline stage: Execution

This module calls the selected backend (local Ollama or online Fireworks AI) and returns the answer plus usage metadata.
"""

import os
from typing import Any

import requests

from .config_loader import API_CONFIG, SYSTEM_CONFIG


def estimate_tokens(text: str) -> int:
    """Estimate token counts from plain text length."""
    return max(1, len(text) // 4)


def build_usage(prompt: str, response_text: str, provider: str, model: str, source: str = "estimated") -> dict[str, Any]:
    """Create simple token/credit usage metadata for a run."""
    prompt_tokens = estimate_tokens(prompt)
    completion_tokens = estimate_tokens(response_text)
    total_tokens = prompt_tokens + completion_tokens
    rate = 0.0 if provider == "local" else 0.001
    return {
        "provider": provider,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "estimated_credits": round(total_tokens / 1000 * rate, 4),
        "usage_source": source,
    }


def call_ollama(prompt: str, model: str) -> tuple[str, dict[str, Any]]:
    """Call a local Ollama server using the generate API."""
    base_url = API_CONFIG.get("ollama", {}).get("base_url", SYSTEM_CONFIG.get("ollama_base_url", "http://localhost:11434"))
    response = requests.post(
        f"{base_url.rstrip('/')}/api/generate",
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=SYSTEM_CONFIG.get("timeout_seconds", 30),
    )
    response.raise_for_status()
    data = response.json()
    answer = data.get("response", "").strip()
    return answer, build_usage(prompt, answer, "local", model)


def call_fireworks(prompt: str, model: str) -> tuple[str, dict[str, Any]]:
    """Call Fireworks AI chat completions endpoint and capture usage metadata if present."""
    fireworks = API_CONFIG.get("fireworks", {})
    api_key = fireworks.get("api_key") or os.environ.get("FIREWORKS_API_KEY", "")
    base_url = fireworks.get("base_url") or os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 512,
    }
    response = requests.post(f"{base_url.rstrip('/')}/chat/completions", headers=headers, json=payload, timeout=SYSTEM_CONFIG.get("timeout_seconds", 30))
    response.raise_for_status()
    data = response.json()
    answer = data["choices"][0]["message"]["content"].strip()
    usage = data.get("usage") or {}
    if isinstance(usage, dict):
        prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
        completion_tokens = int(usage.get("completion_tokens", 0) or 0)
        total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens) or 0)
        estimated_credits = round(total_tokens / 1000 * 0.001, 4) if total_tokens else 0.0
        return answer, {
            "provider": "online",
            "model": model,
            "prompt_tokens": prompt_tokens or estimate_tokens(prompt),
            "completion_tokens": completion_tokens or estimate_tokens(answer),
            "total_tokens": total_tokens or prompt_tokens + completion_tokens,
            "estimated_credits": estimated_credits,
            "usage_source": "api",
        }
    return answer, build_usage(prompt, answer, "online", model)
