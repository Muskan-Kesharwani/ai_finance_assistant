from __future__ import annotations

from typing import Dict, Optional

from src.core.config import load_config
from src.core.llm import OpenAILLMClient
from src.core.prompts import finance_qa_system_prompt
from src.rag.knowledge_base import KnowledgeBase
from src.utils.formatters import EDUCATIONAL_DISCLAIMER


class FinanceQAAgent:
    """Answers general financial education questions from the local knowledge base."""

    def __init__(
        self,
        knowledge_base: Optional[KnowledgeBase] = None,
        llm_client: Optional[OpenAILLMClient] = None,
    ):
        self.kb = knowledge_base or KnowledgeBase()
        config = load_config()
        self.llm_client = llm_client if llm_client is not None else (
            OpenAILLMClient(config=config) if config.openai_enabled else None
        )

    def answer(self, question: str, category: Optional[str] = None, user_context: Optional[str] = None) -> Dict:
        prompt_profile = self.system_prompt(category=category)
        assistant_response = self._assistant_meta_response(question)
        if assistant_response:
            assistant_response["prompt_profile"] = prompt_profile
            assistant_response["user_context_applied"] = bool(user_context)
            return assistant_response

        relevant = self.kb.search(question, max_results=3, category=category)

        if not relevant:
            return {
                "agent": "finance_qa",
                "answer": (
                    "I couldn't find a grounded answer in the current knowledge base yet. "
                    "Try asking about stocks, ETFs, diversification, taxes, retirement, or risk."
                ),
                "sources": [],
                "prompt_profile": prompt_profile,
                "user_context_applied": bool(user_context),
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }

        lead = relevant[0]
        answer, answer_mode = self._compose_answer(question, lead, relevant, category, user_context)
        return {
            "agent": "finance_qa",
            "answer": answer,
            "sources": self.kb.format_sources(relevant),
            "answer_mode": answer_mode,
            "prompt_profile": prompt_profile,
            "user_context_applied": bool(user_context),
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    def _compose_answer(
        self,
        question: str,
        article: Dict,
        relevant: list[Dict],
        category: Optional[str],
        user_context: Optional[str],
    ) -> tuple[str, str]:
        if self.llm_client and self.llm_client.enabled:
            try:
                answer = self.llm_client.generate_grounded_answer(
                    question,
                    relevant,
                    category=category,
                    system_prompt=self.system_prompt(category=category),
                    user_context=user_context,
                )
            except TypeError:
                answer = self.llm_client.generate_grounded_answer(question, relevant, category=category)
            except Exception:
                answer = None

            if answer:
                return answer, "llm_grounded"

            try:
                # Preserve the pre-prompt-refactor behavior for simple stubs and partial clients.
                answer = self.llm_client.generate_grounded_answer(question, relevant, category=category)
                if answer:
                    return answer, "llm_grounded"
            except Exception:
                pass

        return self._compose_local_summary(article, answer_question=question, user_context=user_context), "local_summary"

    @staticmethod
    def system_prompt(category: Optional[str] = None) -> str:
        return finance_qa_system_prompt(category=category)

    def _assistant_meta_response(self, question: str) -> Optional[Dict]:
        text = (question or "").strip().lower()
        if not text:
            return None

        if text in {"hi", "hello", "hey", "hii", "hey there", "hello there"}:
            return {
                "agent": "finance_qa",
                "answer": (
                    "Hi! I’m the AI Finance Assistant. I can help with investing basics, diversification, "
                    "portfolio analysis, market snapshots, retirement planning, and tax education. "
                    "Try asking a concept question or a multi-agent prompt with holdings, goals, and tax considerations."
                ),
                "sources": [],
                "answer_mode": "assistant_greeting",
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }

        if any(phrase in text for phrase in ["who are you", "who r you", "what are you", "what can you do"]):
            return {
                "agent": "finance_qa",
                "answer": (
                    "I’m the AI Finance Assistant. I help explain investing, diversification, taxes, retirement, "
                    "portfolio basics, market data, and goal planning in simple language. "
                    "I’m built for education and guidance, not personalized financial advice."
                ),
                "sources": [],
                "answer_mode": "assistant_identity",
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }

        return None

    def _compose_local_summary(self, article: Dict, answer_question: Optional[str], user_context: Optional[str]) -> str:
        content = article["content"].strip()
        sentences = [segment.strip() for segment in content.split(".") if segment.strip()]
        if not sentences:
            return "I found a related topic, but the article content is empty."

        summary = ". ".join(sentences[:3]).strip()
        if not summary.endswith("."):
            summary += "."

        context_prefix = ""
        if user_context:
            context_prefix = "Using your saved profile and portfolio context where relevant, "

        if answer_question:
            return (
                f"{context_prefix}here’s a grounded explanation for '{answer_question}': "
                f"{summary} Key topic: {article['title']}."
            )
        return summary
