import unittest
from unittest.mock import patch

from src.agents.market_agent import MarketAgent


class MarketAgentTests(unittest.TestCase):
    def test_market_agent_uses_fallback_quote_when_yfinance_fails(self):
        class BrokenTicker:
            @property
            def info(self):
                raise RuntimeError("network unavailable")

        with patch("src.agents.market_agent.yf.Ticker", lambda symbol: BrokenTicker()):
            MarketAgent._fetch_quote.cache_clear()
            result = MarketAgent().get_price("AAPL")

        self.assertEqual(result["symbol"], "AAPL")
        self.assertIsNotNone(result["price"])

    def test_market_agent_tries_india_symbol_suffixes(self):
        MarketAgent._fetch_quote.cache_clear()
        result = MarketAgent().get_price("RELIANCE")
        self.assertEqual(result["symbol"], "RELIANCE.NS")
        self.assertEqual(result["currency"], "INR")

    def test_market_agent_skips_incomplete_primary_symbol_and_uses_ns_candidate(self):
        class StubTicker:
            def __init__(self, symbol):
                self.symbol = symbol

            @property
            def info(self):
                if self.symbol == "RELIANCE":
                    return {"longName": "Reliance Placeholder"}
                if self.symbol == "RELIANCE.NS":
                    return {
                        "longName": "Reliance Industries Limited",
                        "currentPrice": 2948.5,
                        "previousClose": 2922.4,
                        "currency": "INR",
                        "marketCap": 19950000000000,
                    }
                return {}

        with patch("src.agents.market_agent.yf.Ticker", lambda symbol: StubTicker(symbol)):
            MarketAgent._fetch_quote.cache_clear()
            result = MarketAgent().get_price("RELIANCE")

        self.assertEqual(result["symbol"], "RELIANCE.NS")
        self.assertEqual(result["currency"], "INR")
        self.assertEqual(result["price"], 2948.5)


if __name__ == "__main__":
    unittest.main()
