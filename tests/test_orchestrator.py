import tempfile
import unittest

from src.core.memory_store import UserMemoryStore
from src.workflow.orchestrator import ConversationState, FinanceAssistantOrchestrator


class OrchestratorTests(unittest.TestCase):
    def test_orchestrator_handles_goal_queries(self):
        orchestrator = FinanceAssistantOrchestrator()
        state = ConversationState(user_profile={"risk_level": "moderate"})

        result = orchestrator.handle_query(
            "Help me plan a $60000 emergency fund in 4 years with monthly 1200",
            state,
        )

        self.assertEqual(result["agent"], "goal_planning")
        self.assertEqual(result["required_monthly_savings"], 1250.0)
        self.assertEqual(result["history_length"], 2)

    def test_orchestrator_handles_portfolio_queries_from_plain_text(self):
        orchestrator = FinanceAssistantOrchestrator()

        result = orchestrator.handle_query(
            "Analyze my holdings: AAPL 10 shares at 170 now 190; MSFT 5 shares at 380 now 420"
        )

        self.assertEqual(result["agent"], "portfolio_analysis")
        self.assertEqual(result["largest_position"], "MSFT")
        self.assertEqual(result["position_count"], 2)

    def test_orchestrator_routes_general_diversification_to_finance_qa(self):
        orchestrator = FinanceAssistantOrchestrator()

        result = orchestrator.handle_query("What is diversification and why does it matter?")

        self.assertEqual(result["agent"], "finance_qa")
        self.assertTrue(result["sources"])

    def test_orchestrator_runs_multiple_agents_for_multi_intent_query(self):
        orchestrator = FinanceAssistantOrchestrator()
        state = ConversationState(user_profile={"risk_level": "moderate"})

        result = orchestrator.handle_query(
            "Explain diversification, analyze AAPL 10 shares at 170 now 190, "
            "help me plan retirement in 20 years with monthly 1000, and mention tax considerations.",
            state,
        )

        self.assertEqual(result["agent"], "multi_agent")
        self.assertIn("finance_qa", result["agents"])
        self.assertIn("portfolio_analysis", result["agents"])
        self.assertIn("goal_planning", result["agents"])
        self.assertIn("tax_education", result["agents"])
        self.assertIn("Finance Q&A:", result["answer"])
        self.assertIn("Portfolio Analysis:", result["answer"])

    def test_orchestrator_uses_saved_portfolio_for_logged_in_user(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = UserMemoryStore(f"{tmpdir}/assistant.db")
            orchestrator = FinanceAssistantOrchestrator(memory_store=store)
            orchestrator.save_user_profile("alice", risk_level="moderate", experience="beginner")
            orchestrator.save_portfolio(
                "alice",
                [
                    {"symbol": "AAPL", "shares": 10, "cost_basis": 170, "current_price": 190},
                    {"symbol": "MSFT", "shares": 5, "cost_basis": 380, "current_price": 420},
                ],
            )
            state = orchestrator.load_state_for_user("alice")

            result = orchestrator.handle_query("Analyze my portfolio", state, username="alice")

            self.assertEqual(result["agent"], "portfolio_analysis")
            self.assertEqual(result["largest_position"], "MSFT")
            self.assertTrue(result["used_saved_portfolio"])

    def test_orchestrator_applies_saved_user_context_to_finance_qa(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = UserMemoryStore(f"{tmpdir}/assistant.db")
            orchestrator = FinanceAssistantOrchestrator(memory_store=store)
            orchestrator.save_user_profile("bob", risk_level="conservative", experience="beginner")
            orchestrator.save_portfolio(
                "bob",
                [{"symbol": "VOO", "shares": 8, "cost_basis": 430, "current_price": 480}],
            )
            state = orchestrator.load_state_for_user("bob")

            result = orchestrator.handle_query("What is diversification?", state, username="bob")

            self.assertEqual(result["agent"], "finance_qa")
            self.assertTrue(result["user_context_applied"])

    def test_orchestrator_routes_portfolio_risk_follow_up_to_portfolio_agent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = UserMemoryStore(f"{tmpdir}/assistant.db")
            orchestrator = FinanceAssistantOrchestrator(memory_store=store)
            orchestrator.save_user_profile("carol", risk_level="moderate", experience="beginner")
            orchestrator.save_portfolio(
                "carol",
                [
                    {"symbol": "VOO", "shares": 8, "cost_basis": 430, "current_price": 480},
                    {"symbol": "AAPL", "shares": 3, "cost_basis": 170, "current_price": 190},
                ],
            )
            state = orchestrator.load_state_for_user("carol")

            first_result = orchestrator.handle_query("how is my portfolio", state, username="carol")
            follow_up_result = orchestrator.handle_query("is it risky ?", state, username="carol")

            self.assertEqual(first_result["agent"], "portfolio_analysis")
            self.assertEqual(follow_up_result["agent"], "portfolio_analysis")
            self.assertIn("risk", follow_up_result["summary"].lower())
            self.assertEqual(follow_up_result["route_reason"], "portfolio follow-up context")

    def test_orchestrator_routes_portfolio_suggestion_follow_up_to_portfolio_agent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = UserMemoryStore(f"{tmpdir}/assistant.db")
            orchestrator = FinanceAssistantOrchestrator(memory_store=store)
            orchestrator.save_user_profile("dave", risk_level="moderate", experience="beginner")
            orchestrator.save_portfolio(
                "dave",
                [
                    {"symbol": "VOO", "shares": 8, "cost_basis": 430, "current_price": 480},
                    {"symbol": "AAPL", "shares": 3, "cost_basis": 170, "current_price": 190},
                ],
            )
            state = orchestrator.load_state_for_user("dave")

            orchestrator.handle_query("how is my portfolio", state, username="dave")
            orchestrator.handle_query("is it risky ?", state, username="dave")
            suggestion_result = orchestrator.handle_query("can you suugest ?", state, username="dave")

            self.assertEqual(suggestion_result["agent"], "portfolio_analysis")
            self.assertIn("suggestion", suggestion_result["summary"].lower())
            self.assertIn("diversification", suggestion_result["summary"].lower())
            self.assertEqual(suggestion_result["route_reason"], "portfolio follow-up context")


if __name__ == "__main__":
    unittest.main()
