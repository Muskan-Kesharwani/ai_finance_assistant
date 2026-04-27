import unittest

from src.agents.finance_qa_agent import FinanceQAAgent
from src.agents.tax_education_agent import TaxEducationAgent
from src.rag.knowledge_base import KnowledgeBase


class TaxEducationAgentTests(unittest.TestCase):
    def test_tax_agent_falls_back_to_retirement_category(self):
        qa_agent = FinanceQAAgent(knowledge_base=KnowledgeBase(data_path="src/data/finance_articles.json"))
        agent = TaxEducationAgent(qa_agent=qa_agent)

        result = agent.explain("What is a 401(k)?")

        self.assertEqual(result["agent"], "tax_education")
        self.assertTrue(result["sources"])
        self.assertTrue(any("401(k)" in source["title"] for source in result["sources"]))


if __name__ == "__main__":
    unittest.main()
