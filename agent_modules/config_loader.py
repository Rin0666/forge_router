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


def load_env_file(path: Path) -> None:
    """Load simple KEY=VALUE lines into the environment when unset."""
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_json(path: Path, default: Any) -> Any:
    """Load JSON from disk, falling back to a default value on failure."""
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
            return default


load_env_file(ROOT / ".env")

SYSTEM_CONFIG = load_json(CONFIG_DIR / "system_config.json", {
    "mode": "auto",
    "default_provider": "local",
    "fallback_provider": "online",
    "ollama_base_url": "http://localhost:11434",
    "local_model": "gemma4:e4b",
    "fireworks_model": "accounts/fireworks/models/minimax-m1",
    "local_answer_threshold": 0.72,
    "timeout_seconds": 30,
    "max_retries": 2,
})
SYSTEM_CONFIG["ollama_base_url"] = os.environ.get("OLLAMA_BASE_URL", SYSTEM_CONFIG.get("ollama_base_url", "http://localhost:11434"))
SYSTEM_CONFIG["mode"] = os.environ.get("AGENT_MODE", SYSTEM_CONFIG.get("mode", "local"))
SYSTEM_CONFIG["local_model"] = os.environ.get("OLLAMA_MODEL", SYSTEM_CONFIG.get("local_model", "gemma4:e4b"))
SYSTEM_CONFIG["fireworks_model"] = os.environ.get("FIREWORKS_MODEL", SYSTEM_CONFIG.get("fireworks_model", "accounts/fireworks/models/minimax-m1"))

MODELS_CONFIG = load_json(CONFIG_DIR / "models.json", {
    "small": {"provider": "auto", "name": "gemma4:e4b", "online_name": "accounts/fireworks/models/minimax-m1"},
    "medium": {"provider": "auto", "name": "gemma4:e4b", "online_name": "accounts/fireworks/models/minimax-m1"},
    "large": {"provider": "auto", "name": "gemma4:e4b", "online_name": "accounts/fireworks/models/minimax-m1"},
})

API_CONFIG = load_json(CONFIG_DIR / "api_keys.json", {
    "fireworks": {
        "api_key": os.environ.get("FIREWORKS_API_KEY", ""),
        "base_url": os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1"),
        "allowed_models": os.environ.get("ALLOWED_MODELS", "").split(",") if os.environ.get("ALLOWED_MODELS") else [],
    },
    "ollama": {
        "base_url": os.environ.get("OLLAMA_BASE_URL", SYSTEM_CONFIG.get("ollama_base_url", "http://localhost:11434")),
    },
})
API_CONFIG.setdefault("ollama", {})["base_url"] = os.environ.get("OLLAMA_BASE_URL", API_CONFIG.get("ollama", {}).get("base_url", SYSTEM_CONFIG["ollama_base_url"]))
API_CONFIG.setdefault("fireworks", {})["api_key"] = os.environ.get("FIREWORKS_API_KEY", API_CONFIG.get("fireworks", {}).get("api_key", ""))
API_CONFIG.setdefault("fireworks", {})["base_url"] = os.environ.get("FIREWORKS_BASE_URL", API_CONFIG.get("fireworks", {}).get("base_url", "https://api.fireworks.ai/inference/v1"))

PROMPT_CONFIG = load_json(CONFIG_DIR / "system_prompts.json", {
    "small": "You are a cost-efficient assistant. Answer briefly and clearly.",
    "medium": "You are a pragmatic assistant. Give a useful and concise answer.",
    "large": "You are a careful reasoning assistant. Provide a detailed but concise answer.",
})
