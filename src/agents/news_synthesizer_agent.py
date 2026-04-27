from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from src.agents.market_agent import MarketAgent
from src.core.prompts import news_synthesizer_system_prompt
from src.utils.formatters import EDUCATIONAL_DISCLAIMER


class NewsSynthesizerAgent:
    """
    Builds a concise market-news style brief from live quote moves.
    This is an MVP fallback when no dedicated news feed is configured.
    """

    def __init__(self, market_agent: Optional[MarketAgent] = None):
        self.market_agent = market_agent or MarketAgent()

    def summarize(self, symbols: Iterable[str]) -> Dict:
        quotes = self.market_agent.get_market_overview(symbols)
        if not quotes:
            return {
                "agent": "news_synthesizer",
                "summary": "No market snapshot was available for the requested symbols.",
                "items": [],
                "prompt_profile": self.system_prompt(),
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }

        items: List[str] = []
        for quote in quotes:
            move = quote["change_percent"]
            if move is None:
                items.append(f"{quote['symbol']}: live move unavailable, current price {quote['price']}.")
                continue
            tone = "gaining" if move > 0 else "slipping" if move < 0 else "holding steady"
            items.append(f"{quote['symbol']} is {tone} at {quote['price']} {quote['currency']} ({move}%).")

        return {
            "agent": "news_synthesizer",
            "summary": "Market snapshot: " + " ".join(items),
            "items": items,
            "prompt_profile": self.system_prompt(),
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    @staticmethod
    def system_prompt() -> str:
        return news_synthesizer_system_prompt()
