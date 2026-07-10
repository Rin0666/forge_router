"""Configuration loader module.

Pipeline stage: Setup / configuration

This module loads runtime settings, model routing rules, prompts, and API configuration from the config directory.
"""

import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"


def load_json(path: Path, default: Any) -> Any:
    """Load JSON from disk, falling back to a default value on failure."""
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return default


SYSTEM_CONFIG = load_json(CONFIG_DIR / "system_config.json", {
    "mode": "local",
    "default_provider": "local",
    "fallback_provider": "online",
    "ollama_base_url": "http://localhost:11434",
    "timeout_seconds": 30,
    "max_retries": 2,
})

MODELS_CONFIG = load_json(CONFIG_DIR / "models.json", {
    "small": {"provider": "local", "name": "gemma4"},
    "medium": {"provider": "local", "name": "gemma4"},
    "large": {"provider": "local", "name": "gemma4"},
})

API_CONFIG = load_json(CONFIG_DIR / "api_keys.json", {
    "fireworks": {
        "api_key": os.environ.get("FIREWORKS_API_KEY", ""),
        "base_url": os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1"),
        "allowed_models": os.environ.get("ALLOWED_MODELS", "").split(",") if os.environ.get("ALLOWED_MODELS") else [],
    },
    "ollama": {
        "base_url": SYSTEM_CONFIG.get("ollama_base_url", "http://localhost:11434"),
    },
})

PROMPT_CONFIG = load_json(CONFIG_DIR / "system_prompts.json", {
    "small": "You are a cost-efficient assistant. Answer briefly and clearly.",
    "medium": "You are a pragmatic assistant. Give a useful and concise answer.",
    "large": "You are a careful reasoning assistant. Provide a detailed but concise answer.",
})
