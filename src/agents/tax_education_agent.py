from __future__ import annotations

from typing import Dict, Optional

from src.agents.finance_qa_agent import FinanceQAAgent
from src.core.prompts import tax_education_system_prompt
from src.utils.formatters import EDUCATIONAL_DISCLAIMER


class TaxEducationAgent:
    """Specialized wrapper for tax-related education queries."""

    TAX_KEYWORDS = (
        "tax",
        "taxes",
        "capital gain",
        "harvest",
        "deduction",
        "deduct",
        "ira",
        "401k",
        "401(k)",
        "roth",
        "retirement",
        "ltcg",
        "stcg",
    )

    def __init__(self, qa_agent: Optional[FinanceQAAgent] = None):
        self.qa_agent = qa_agent or FinanceQAAgent()

    def explain(self, question: str, user_context: Optional[str] = None) -> Dict:
        prompt_profile = self.system_prompt()
        text = (question or "").strip().lower()
        if not any(keyword in text for keyword in self.TAX_KEYWORDS):
            return {
                "agent": "tax_education",
                "answer": (
                    "I’m the tax education agent. Ask me about capital gains, tax loss harvesting, "
                    "IRAs, 401(k)s, or retirement-account basics."
                ),
                "sources": [],
                "prompt_profile": prompt_profile,
                "user_context_applied": bool(user_context),
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }

        for category in ("taxes", "retirement", None):
            result = self.qa_agent.answer(question, category=category, user_context=user_context)
            if result.get("sources"):
                result["agent"] = "tax_education"
                result["prompt_profile"] = prompt_profile
                result["user_context_applied"] = bool(user_context)
                result["disclaimer"] = EDUCATIONAL_DISCLAIMER
                return result

        return {
            "agent": "tax_education",
            "answer": (
                "I couldn't find a grounded tax explanation in the current knowledge base yet. "
                "Try asking about tax loss harvesting, capital gains, IRAs, or 401(k) accounts."
            ),
            "sources": [],
            "prompt_profile": prompt_profile,
            "user_context_applied": bool(user_context),
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    @staticmethod
    def system_prompt() -> str:
        return tax_education_system_prompt()
