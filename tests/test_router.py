import unittest

from src.workflow.router import WorkflowRouter


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.router = WorkflowRouter()

    def test_router_picks_tax_agent(self):
        route = self.router.route("How does tax loss harvesting work?")
        self.assertEqual(route["agent"], "tax_education")

    def test_router_picks_goal_agent(self):
        route = self.router.route("Help me plan to save for retirement")
        self.assertEqual(route["agent"], "goal_planning")

    def test_router_picks_portfolio_agent_for_share_pattern(self):
        route = self.router.route("Review AAPL 10 shares at 170 now 190 and VOO 8 shares at 430 now 480")
        self.assertEqual(route["agent"], "portfolio_analysis")

    def test_router_keeps_general_diversification_question_in_finance_qa(self):
        route = self.router.route("What is diversification and why does it matter?")
        self.assertEqual(route["agent"], "finance_qa")

    def test_router_detects_multiple_agents_for_multi_intent_query(self):
        route = self.router.route(
            "Explain diversification, analyze AAPL 10 shares at 170 now 190, "
            "help me plan retirement in 20 years, and mention tax considerations."
        )
        self.assertEqual(route["agent"], "multi_agent")
        self.assertIn("finance_qa", route["agents"])
        self.assertIn("portfolio_analysis", route["agents"])
        self.assertIn("goal_planning", route["agents"])
        self.assertIn("tax_education", route["agents"])

    def test_router_uses_saved_portfolio_language_for_portfolio_agent(self):
        route = self.router.route("Analyze my portfolio and tell me if I am diversified")
        self.assertIn("portfolio_analysis", route.get("agents", [route["agent"]]))

    def test_router_uses_recent_portfolio_context_for_risk_follow_up(self):
        history = [
            {"role": "user", "content": "how is my portfolio"},
            {
                "role": "assistant",
                "content": "The portfolio's largest position is VOO at 51.75%. The simple diversification score is 48.25/100, where higher is better.",
            },
        ]

        route = self.router.route("is it risky ?", history=history)

        self.assertEqual(route["agent"], "portfolio_analysis")
        self.assertEqual(route["reason"], "portfolio follow-up context")

    def test_router_uses_recent_portfolio_context_for_suggestion_follow_up(self):
        history = [
            {"role": "user", "content": "how is my portfolio"},
            {
                "role": "assistant",
                "content": "The portfolio's largest position is VOO at 51.75%. The simple diversification score is 48.25/100, where higher is better.",
            },
            {"role": "user", "content": "is it risky ?"},
            {
                "role": "assistant",
                "content": "Yes, there is meaningful concentration risk here because VOO is 51.75% of the portfolio.",
            },
        ]

        route = self.router.route("can you suugest ?", history=history)

        self.assertEqual(route["agent"], "portfolio_analysis")
        self.assertEqual(route["reason"], "portfolio follow-up context")


if __name__ == "__main__":
    unittest.main()
