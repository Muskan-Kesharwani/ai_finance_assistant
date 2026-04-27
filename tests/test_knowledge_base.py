import unittest
from pathlib import Path

from src.rag.knowledge_base import KnowledgeBase


class KnowledgeBaseTests(unittest.TestCase):
    def setUp(self):
        self.kb = KnowledgeBase(data_path=str(Path("src/data/finance_articles.json")))

    def test_search_returns_relevant_article(self):
        results = self.kb.search("What is diversification?", max_results=2)
        self.assertTrue(results)
        self.assertTrue(any("Diversification" in item["title"] for item in results))

    def test_category_filter_limits_results(self):
        results = self.kb.search("tax loss", category="taxes")
        self.assertTrue(results)
        self.assertTrue(all(item["category"] == "taxes" for item in results))


if __name__ == "__main__":
    unittest.main()
