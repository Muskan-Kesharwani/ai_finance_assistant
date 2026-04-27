from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

import yaml
from dotenv import load_dotenv


@dataclass
class AppConfig:
    raw: Dict[str, Any]

    @property
    def app_name(self) -> str:
        return self.raw.get("app", {}).get("name", "AI Finance Assistant")

    @property
    def llm_model(self) -> str:
        return os.getenv("FINANCE_ASSISTANT_MODEL", self.raw.get("llm", {}).get("model", "gpt-4"))

    @property
    def temperature(self) -> float:
        return float(self.raw.get("llm", {}).get("temperature", 0.3))

    @property
    def llm_provider(self) -> str:
        return os.getenv("FINANCE_ASSISTANT_LLM_PROVIDER", self.raw.get("llm", {}).get("provider", "openai"))

    @property
    def openai_api_key(self) -> str:
        return os.getenv("OPENAI_API_KEY", "").strip()

    @property
    def openai_enabled(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def storage_path(self) -> str:
        return os.getenv(
            "FINANCE_ASSISTANT_DB_PATH",
            self.raw.get("storage", {}).get("path", "src/data/finance_assistant.db"),
        )


def load_config(path: str | None = None) -> AppConfig:
    config_path = Path(path or "config.yaml")
    env_candidates = [
        config_path.parent / ".env",
        config_path.parent / ".env.local",
        config_path.parent / ".env" / ".env",
    ]
    env_path = next((candidate for candidate in env_candidates if candidate.is_file()), None)
    load_dotenv(env_path)
    if not config_path.exists():
        return AppConfig(raw={})
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return AppConfig(raw=data)
