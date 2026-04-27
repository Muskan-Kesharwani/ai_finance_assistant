import unittest

from src.agents.goal_planning_agent import GoalPlanningAgent


class GoalPlanningAgentTests(unittest.TestCase):
    def test_goal_plan_includes_projection_and_gap(self):
        agent = GoalPlanningAgent()

        result = agent.plan(
            goal_name="House down payment",
            target_amount=50000,
            years=5,
            monthly_budget=500,
            risk_level="moderate",
        )

        self.assertEqual(result["agent"], "goal_planning")
        self.assertEqual(result["required_monthly_savings"], 833.33)
        self.assertEqual(result["additional_monthly_needed"], 333.33)
        self.assertGreater(result["projected_contributions"], 30000)


if __name__ == "__main__":
    unittest.main()
