import unittest

from src.agents.finance_qa_agent import FinanceQAAgent
from src.rag.knowledge_base import KnowledgeBase


class StubLLMClient:
    enabled = True

    def generate_grounded_answer(self, question, articles, category=None):
        return f"LLM answer for {question} using {articles[0]['title']}"


class FinanceQAAgentTests(unittest.TestCase):
    def test_finance_qa_uses_llm_when_available(self):
        agent = FinanceQAAgent(
            knowledge_base=KnowledgeBase(data_path="src/data/finance_articles.json"),
            llm_client=StubLLMClient(),
        )

        result = agent.answer("What is diversification?")

        self.assertEqual(result["agent"], "finance_qa")
        self.assertEqual(result["answer_mode"], "llm_grounded")
        self.assertIn("LLM answer", result["answer"])


if __name__ == "__main__":
    unittest.main()
