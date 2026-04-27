import unittest

from src.agents.finance_qa_agent import FinanceQAAgent
from src.agents.goal_planning_agent import GoalPlanningAgent
from src.agents.market_agent import MarketAgent
from src.agents.news_synthesizer_agent import NewsSynthesizerAgent
from src.agents.portfolio_agent import PortfolioAgent
from src.agents.tax_education_agent import TaxEducationAgent


class PromptGuardrailTests(unittest.TestCase):
    def test_finance_qa_greeting_returns_welcome_response(self):
        result = FinanceQAAgent().answer("hi")

        self.assertEqual(result["answer_mode"], "assistant_greeting")
        self.assertIn("AI Finance Assistant", result["answer"])

    def test_finance_qa_identity_prompt_returns_identity_response(self):
        result = FinanceQAAgent().answer("Who r you")

        self.assertEqual(result["answer_mode"], "assistant_identity")
        self.assertIn("AI Finance Assistant", result["answer"])
        self.assertIn("Finance Q&A Agent", result["prompt_profile"])

    def test_tax_agent_rejects_off_topic_prompt(self):
        result = TaxEducationAgent().explain("Who r you")

        self.assertEqual(result["agent"], "tax_education")
        self.assertIn("tax education agent", result["answer"])
        self.assertEqual(result["sources"], [])
        self.assertIn("Tax Education Agent", result["prompt_profile"])

    def test_each_agent_has_a_distinct_prompt_profile(self):
        prompts = {
            "finance_qa": FinanceQAAgent.system_prompt(),
            "portfolio_analysis": PortfolioAgent.system_prompt(),
            "market_analysis": MarketAgent.system_prompt(),
            "goal_planning": GoalPlanningAgent.system_prompt(),
            "news_synthesizer": NewsSynthesizerAgent.system_prompt(),
            "tax_education": TaxEducationAgent.system_prompt(),
        }

        self.assertEqual(len(prompts), len(set(prompts.values())))
        self.assertIn("Portfolio Analysis Agent", prompts["portfolio_analysis"])
        self.assertIn("Market Analysis Agent", prompts["market_analysis"])
        self.assertIn("Goal Planning Agent", prompts["goal_planning"])
        self.assertIn("News Synthesizer Agent", prompts["news_synthesizer"])


if __name__ == "__main__":
    unittest.main()
