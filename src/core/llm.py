from __future__ import annotations

from typing import Dict, Iterable, Optional

from openai import OpenAI

from src.core.config import AppConfig, load_config
from src.core.prompts import finance_qa_system_prompt


class OpenAILLMClient:
    """Minimal wrapper for grounded answer generation."""

    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or load_config()
        self.client = OpenAI(api_key=self.config.openai_api_key)

    @property
    def enabled(self) -> bool:
        return bool(self.config.openai_enabled)

    def generate_grounded_answer(
        self,
        question: str,
        articles: Iterable[Dict],
        category: Optional[str] = None,
        system_prompt: Optional[str] = None,
        user_context: Optional[str] = None,
    ) -> str:
        article_block = "\n\n".join(
            f"Title: {article.get('title', 'Untitled')}\n"
            f"Category: {article.get('category', 'general')}\n"
            f"Content: {article.get('content', '').strip()}"
            for article in articles
        )
        category_hint = f"Focus area: {category}." if category else "Focus area: general finance education."
        system_message = system_prompt or finance_qa_system_prompt(category=category)
        user_context_block = f"Known user context:\n{user_context}\n\n" if user_context else ""

        response = self.client.responses.create(
            model=self.config.llm_model,
            temperature=self.config.temperature,
            input=[
                {
                    "role": "system",
                    "content": system_message,
                },
                {
                    "role": "user",
                    "content": (
                        f"{category_hint}\n"
                        f"Question: {question}\n\n"
                        f"{user_context_block}"
                        f"Grounding context:\n{article_block}\n\n"
                        "Write a short educational answer with plain language and no bullet nesting."
                    ),
                },
            ],
        )
        return (response.output_text or "").strip()
