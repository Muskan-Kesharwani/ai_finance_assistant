from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.agents.finance_qa_agent import FinanceQAAgent
from src.agents.goal_planning_agent import GoalPlanningAgent
from src.agents.market_agent import MarketAgent, SAMPLE_QUOTES
from src.agents.news_synthesizer_agent import NewsSynthesizerAgent
from src.agents.portfolio_agent import PortfolioAgent
from src.agents.tax_education_agent import TaxEducationAgent
from src.core.config import load_config
from src.core.memory_store import UserMemoryStore
from src.workflow.router import WorkflowRouter


@dataclass
class ConversationState:
    history: List[Dict[str, str]] = field(default_factory=list)
    user_profile: Dict[str, str] = field(default_factory=dict)


class FinanceAssistantOrchestrator:
    """Simple stateful orchestrator for the six-agent MVP."""

    def __init__(self, memory_store: Optional[UserMemoryStore] = None):
        config = load_config()
        self.router = WorkflowRouter()
        self.memory_store = memory_store or UserMemoryStore(config.storage_path)
        self.market_agent = MarketAgent()
        self.qa_agent = FinanceQAAgent()
        self.portfolio_agent = PortfolioAgent(market_agent=self.market_agent)
        self.goal_agent = GoalPlanningAgent()
        self.news_agent = NewsSynthesizerAgent(market_agent=self.market_agent)
        self.tax_agent = TaxEducationAgent(qa_agent=self.qa_agent)

    def load_state_for_user(self, username: str) -> ConversationState:
        profile = self.memory_store.load_user_profile(username)
        history = self.memory_store.load_messages(username)
        return ConversationState(history=history, user_profile=profile)

    def save_user_profile(self, username: str, risk_level: str, experience: str) -> Dict:
        return self.memory_store.update_user_profile(username, risk_level=risk_level, experience=experience)

    def save_portfolio(self, username: str, holdings: List[Dict]) -> None:
        self.memory_store.replace_portfolio(username, holdings)

    def load_portfolio(self, username: str) -> List[Dict]:
        return self.memory_store.load_portfolio(username)

    def handle_query(self, query: str, state: Optional[ConversationState] = None, username: Optional[str] = None) -> Dict:
        state = state or ConversationState()
        active_username = (username or state.user_profile.get("username") or "").strip().lower() or None
        if active_username:
            state.user_profile["username"] = active_username
        route = self.router.route(query, history=state.history)
        state.history.append({"role": "user", "content": query})
        if active_username:
            self.memory_store.save_message(active_username, "user", query)

        agent_names = route.get("agents") or [route["agent"]]
        if len(agent_names) > 1:
            result = self._handle_multi_agent_query(query, agent_names, state, active_username)
        else:
            result = self._run_agent(agent_names[0], query, state, active_username)

        state.history.append({"role": "assistant", "content": result.get("answer") or result.get("summary", "")})
        if active_username:
            assistant_content = result.get("answer") or result.get("summary", "")
            self.memory_store.save_message(active_username, "assistant", assistant_content)
        result["route_reason"] = route["reason"]
        result["history_length"] = len(state.history)
        return result

    def _handle_multi_agent_query(
        self,
        query: str,
        agent_names: List[str],
        state: ConversationState,
        username: Optional[str],
    ) -> Dict:
        results: List[Dict] = []
        for agent_name in agent_names:
            results.append(self._run_agent(agent_name, query, state, username))

        combined_answer = self._combine_agent_results(results)
        combined_sources: List[Dict] = []
        for result in results:
            for source in result.get("sources", []):
                if source not in combined_sources:
                    combined_sources.append(source)

        return {
            "agent": "multi_agent",
            "agents": agent_names,
            "answer": combined_answer,
            "sources": combined_sources,
            "agent_results": results,
            "disclaimer": next(
                (result.get("disclaimer") for result in results if result.get("disclaimer")),
                None,
            ),
        }

    def _run_agent(self, agent_name: str, query: str, state: ConversationState, username: Optional[str]) -> Dict:
        user_context = self.memory_store.build_user_context(username) if username else None
        if agent_name == "market_analysis":
            symbols = self._extract_symbols(query)
            if symbols:
                overview = self.market_agent.get_market_overview(symbols)
                if len(overview) == 1:
                    return overview[0]
                return {
                    "agent": "market_analysis",
                    "summary": "Market snapshot: " + " ".join(item["summary"] for item in overview),
                    "quotes": overview,
                    "prompt_profile": self.market_agent.system_prompt(),
                    "disclaimer": overview[0]["disclaimer"] if overview else None,
                }
            symbol = self._extract_symbol(query) or "AAPL"
            return self.market_agent.get_price(symbol)

        if agent_name == "portfolio_analysis":
            holdings = self._extract_portfolio_holdings(query)
            if not holdings and username:
                holdings = self.memory_store.load_portfolio(username)
            if holdings:
                result = self.portfolio_agent.analyze(holdings, question=query)
                if username:
                    result["used_saved_portfolio"] = not bool(self._extract_portfolio_holdings(query))
                return result
            return {
                "agent": "portfolio_analysis",
                "summary": (
                    "I can analyze a portfolio if you provide holdings in a pattern like "
                    "`AAPL 10 shares at 170 now 190; VOO 8 shares at 430 now 480`."
                ),
                "holdings": [],
                "risk_flags": [],
                "recommendations": [],
                "prompt_profile": self.portfolio_agent.system_prompt(),
            }

        if agent_name == "goal_planning":
            return self.goal_agent.plan(**self._extract_goal_details(query, state.user_profile))

        if agent_name == "news_synthesizer":
            symbols = self._extract_symbols(query) or ["AAPL", "MSFT", "SPY"]
            return self.news_agent.summarize(symbols)

        if agent_name == "tax_education":
            return self.tax_agent.explain(query, user_context=user_context)

        return self.qa_agent.answer(query, user_context=user_context)

    def _combine_agent_results(self, results: List[Dict]) -> str:
        sections: List[str] = []
        for result in results:
            agent = result.get("agent")
            if agent == "finance_qa":
                sections.append(f"Finance Q&A: {result.get('answer', '')}")
            elif agent == "portfolio_analysis":
                sections.append(f"Portfolio Analysis: {result.get('summary', '')}")
                recommendations = result.get("recommendations") or []
                if recommendations:
                    sections.append("Portfolio Takeaways: " + " ".join(recommendations[:2]))
            elif agent == "market_analysis":
                sections.append(f"Market Context: {result.get('summary', '')}")
            elif agent == "goal_planning":
                sections.append(f"Goal Planning: {result.get('summary', '')}")
            elif agent == "news_synthesizer":
                sections.append(f"News Summary: {result.get('summary', '')}")
            elif agent == "tax_education":
                sections.append(f"Tax Education: {result.get('answer', '')}")
        return "\n\n".join(section for section in sections if section.strip())

    @staticmethod
    def _extract_symbol(query: str) -> Optional[str]:
        matches = re.findall(r"\b[A-Z]{1,5}\b", query or "")
        if matches:
            return matches[0]

        for token in re.findall(r"\b[a-zA-Z]{1,5}\b", query or ""):
            if token.upper() in SAMPLE_QUOTES:
                return token.upper()
        return None

    @staticmethod
    def _extract_symbols(query: str) -> List[str]:
        matches = re.findall(r"\b[A-Z]{1,5}\b", query or "")
        symbols: List[str] = []
        for match in matches:
            if match not in symbols:
                symbols.append(match)
        return symbols

    @staticmethod
    def _extract_portfolio_holdings(query: str) -> List[Dict]:
        pattern = re.compile(
            r"(?P<symbol>[A-Za-z]{1,5})\s+"
            r"(?P<shares>\d+(?:\.\d+)?)\s+shares?"
            r"(?:\s+at\s+(?P<cost>\d+(?:\.\d+)?))?"
            r"(?:\s+now\s+(?P<price>\d+(?:\.\d+)?))?",
            re.IGNORECASE,
        )
        holdings: List[Dict] = []
        for match in pattern.finditer(query or ""):
            holdings.append(
                {
                    "symbol": match.group("symbol").upper(),
                    "shares": float(match.group("shares")),
                    "cost_basis": float(match.group("cost") or 0),
                    "current_price": float(match.group("price")) if match.group("price") else None,
                }
            )
        return holdings

    @staticmethod
    def _extract_goal_details(query: str, user_profile: Dict[str, str]) -> Dict:
        amount_match = re.search(r"\$?(\d[\d,]*(?:\.\d+)?)", query or "")
        year_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:years?|yrs?)", query or "", re.IGNORECASE)
        monthly_match = re.search(r"(?:monthly|per month|budget)\D+\$?(\d[\d,]*(?:\.\d+)?)", query or "", re.IGNORECASE)

        target_amount = float((amount_match.group(1) if amount_match else "50000").replace(",", ""))
        years = float(year_match.group(1)) if year_match else 5.0
        monthly_budget = float((monthly_match.group(1) if monthly_match else "1000").replace(",", ""))

        cleaned_query = re.sub(r"\$?\d[\d,]*(?:\.\d+)?", "", query or "")
        goal_name = cleaned_query.strip(" ?.") or "financial goal"

        return {
            "goal_name": goal_name[:80],
            "target_amount": target_amount,
            "years": years,
            "monthly_budget": monthly_budget,
            "risk_level": user_profile.get("risk_level", "moderate"),
        }
