import unittest

from src.agents.portfolio_agent import PortfolioAgent


class StubMarketAgent:
    def get_price(self, symbol: str):
        return {"price": {"AAPL": 190.0, "MSFT": 420.0}[symbol]}


class PortfolioAgentTests(unittest.TestCase):
    def test_portfolio_analysis_calculates_weights(self):
        agent = PortfolioAgent(market_agent=StubMarketAgent())
        result = agent.analyze(
            [
                {"symbol": "AAPL", "shares": 10, "cost_basis": 170},
                {"symbol": "MSFT", "shares": 5, "cost_basis": 380},
            ]
        )
        self.assertEqual(result["total_value"], 4000.0)
        self.assertEqual(result["largest_position"], "MSFT")
        self.assertEqual(result["diversification_score"], 47.5)


if __name__ == "__main__":
    unittest.main()
