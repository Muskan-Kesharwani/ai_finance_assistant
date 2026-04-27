from __future__ import annotations

from typing import Dict, List, Optional


class WorkflowRouter:
    """Routes user requests to one or more relevant specialized agents."""

    def route(self, query: str, history: Optional[List[Dict[str, str]]] = None) -> Dict:
        agents = self.route_multi(query, history=history)
        if len(agents) > 1:
            return {
                "agent": "multi_agent",
                "agents": agents,
                "reason": f"multi-agent routing: {', '.join(agents)}",
            }

        agent = agents[0] if agents else "finance_qa"
        return {"agent": agent, "reason": self._reason_for_agent(query, agent, history=history)}

    def route_multi(self, query: str, history: Optional[List[Dict[str, str]]] = None) -> List[str]:
        text = (query or "").strip().lower()
        if not text:
            return ["finance_qa"]

        agents: List[str] = []
        portfolio_detected = any(word in text for word in ["portfolio", "allocation", "holding"]) or (
            "shares" in text and (" at " in text or " now " in text)
        )
        saved_portfolio_reference = any(
            phrase in text
            for phrase in [
                "my portfolio",
                "my holdings",
                "my allocation",
                "am i diversified",
                "my diversification",
            ]
        )
        contextual_portfolio_follow_up = self._is_portfolio_follow_up(text, history)

        if portfolio_detected or saved_portfolio_reference or contextual_portfolio_follow_up:
            agents.append("portfolio_analysis")
        if "diversif" in text and any(word in text for word in ["portfolio", "allocation", "holding", "fund", "etf"]):
            agents.append("portfolio_analysis")
        if any(word in text for word in ["goal", "save", "down payment", "retire by", "plan", "target"]):
            agents.append("goal_planning")
        if any(word in text for word in ["tax", "401k", "ira", "capital gains", "harvest", "roth"]):
            agents.append("tax_education")
        if any(word in text for word in ["news", "headline", "brief", "summary"]):
            agents.append("news_synthesizer")
        if any(word in text for word in ["price", "quote", "ticker", "market", "stock", "etf"]) or (
            "share" in text and not portfolio_detected
        ):
            agents.append("market_analysis")

        # General financial education appears on its own, or alongside multiple specialist tasks.
        if not agents:
            agents = ["finance_qa"]
        elif self._should_include_finance_qa(text, agents):
            agents.insert(0, "finance_qa")

        deduped: List[str] = []
        for agent in agents:
            if agent not in deduped:
                deduped.append(agent)
        return deduped

    def _is_general_finance_question(self, text: str) -> bool:
        return any(
            phrase in text
            for phrase in [
                "what is",
                "why does",
                "how does",
                "explain",
                "difference between",
                "should i know",
                "beginner",
                "meaning of",
                "diversif",
                "risk",
            ]
        )

    def _should_include_finance_qa(self, text: str, specialist_agents: List[str]) -> bool:
        if not self._is_general_finance_question(text):
            return False
        if len(set(specialist_agents)) > 1:
            return True
        return any(
            marker in text
            for marker in [
                " and ",
                " also ",
                " plus ",
                " along with ",
                " as well as ",
                ", and ",
            ]
        )

    def _reason_for_agent(self, query: str, agent: str, history: Optional[List[Dict[str, str]]] = None) -> str:
        text = (query or "").strip().lower()
        if agent == "portfolio_analysis":
            if self._is_portfolio_follow_up(text, history):
                return "portfolio follow-up context"
            if "diversif" in text:
                return "portfolio diversification keywords"
            return "portfolio keywords"
        if agent == "goal_planning":
            return "goal planning keywords"
        if agent == "tax_education":
            return "tax keywords"
        if agent == "news_synthesizer":
            return "news keywords"
        if agent == "market_analysis":
            return "market keywords"
        return "general education fallback"

    def _is_portfolio_follow_up(self, text: str, history: Optional[List[Dict[str, str]]]) -> bool:
        if not history:
            return False

        follow_up_markers = [
            "is it risky",
            "is this risky",
            "too risky",
            "how risky",
            "should i worry",
            "is that risky",
            "what about the risk",
            "am i too concentrated",
            "is it diversified",
            "how diversified",
            "can you suggest",
            "can you suugest",
            "what do you suggest",
            "any suggestions",
            "what should i do",
            "how can i improve it",
            "how to improve it",
        ]
        if not any(marker in text for marker in follow_up_markers):
            return False

        recent_items = history[-4:]
        recent_text = " ".join(item.get("content", "").lower() for item in recent_items)
        portfolio_signals = [
            "portfolio",
            "holdings",
            "largest position",
            "diversification score",
            "allocation",
        ]
        return any(signal in recent_text for signal in portfolio_signals)

    def available_agents(self) -> List[str]:
        return [
            "finance_qa",
            "portfolio_analysis",
            "market_analysis",
            "goal_planning",
            "news_synthesizer",
            "tax_education",
        ]
