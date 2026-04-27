from __future__ import annotations

from typing import Dict, List, Optional

from src.agents.market_agent import MarketAgent
from src.core.prompts import portfolio_analysis_system_prompt
from src.utils.formatters import EDUCATIONAL_DISCLAIMER


class PortfolioAgent:
    """Analyzes portfolio concentration and simple diversification signals."""

    def __init__(self, market_agent: Optional[MarketAgent] = None):
        self.market_agent = market_agent or MarketAgent()

    def analyze(self, holdings: List[Dict], question: Optional[str] = None) -> Dict:
        normalized = self._normalize_holdings(holdings)
        total_value = sum(item["value"] for item in normalized)
        total_cost = sum(item["cost_basis_total"] for item in normalized)
        if total_value <= 0:
            raise ValueError("Portfolio value must be greater than zero.")

        for item in normalized:
            item["weight"] = round((item["value"] / total_value) * 100, 2)

        largest = max(normalized, key=lambda item: item["weight"])
        diversification_score = max(0, round(100 - largest["weight"], 2))
        risk_flags = self._build_risk_flags(normalized, largest)
        total_gain_loss = round(total_value - total_cost, 2)
        total_return_percent = round((total_gain_loss / total_cost) * 100, 2) if total_cost > 0 else None

        return {
            "agent": "portfolio_analysis",
            "total_value": round(total_value, 2),
            "total_cost_basis": round(total_cost, 2),
            "total_gain_loss": total_gain_loss,
            "total_return_percent": total_return_percent,
            "position_count": len(normalized),
            "holdings": normalized,
            "largest_position": largest["symbol"],
            "largest_weight": largest["weight"],
            "diversification_score": diversification_score,
            "risk_flags": risk_flags,
            "recommendations": self._build_recommendations(normalized, largest, diversification_score),
            "summary": self._summary(
                largest["symbol"],
                largest["weight"],
                diversification_score,
                risk_flags,
                question=question,
            ),
            "prompt_profile": self.system_prompt(),
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    @staticmethod
    def system_prompt() -> str:
        return portfolio_analysis_system_prompt()

    def _normalize_holdings(self, holdings: List[Dict]) -> List[Dict]:
        if not holdings:
            raise ValueError("Add at least one holding to analyze the portfolio.")

        normalized: List[Dict] = []
        for holding in holdings:
            symbol = str(holding.get("symbol", "")).strip().upper()
            shares = float(holding.get("shares", 0) or 0)
            cost_basis = float(holding.get("cost_basis", holding.get("purchase_price", 0)) or 0)
            current_price = holding.get("current_price")
            if current_price in (None, "") and symbol:
                quote = self.market_agent.get_price(symbol)
                current_price = quote["price"]
            current_price = float(current_price or 0)
            if shares < 0 or cost_basis < 0 or current_price < 0:
                raise ValueError("Shares, cost basis, and current price must be non-negative numbers.")
            value = round(shares * current_price, 2)
            gain_loss = round((current_price - cost_basis) * shares, 2)
            normalized.append(
                {
                    "symbol": symbol,
                    "shares": shares,
                    "cost_basis": cost_basis,
                    "cost_basis_total": round(cost_basis * shares, 2),
                    "current_price": current_price,
                    "value": value,
                    "gain_loss": gain_loss,
                    "return_percent": round(((current_price - cost_basis) / cost_basis) * 100, 2)
                    if cost_basis > 0
                    else None,
                }
            )
        return normalized

    def _build_risk_flags(self, holdings: List[Dict], largest: Dict) -> List[str]:
        flags: List[str] = []
        if largest["weight"] > 40:
            flags.append("Portfolio is highly concentrated in a single position.")
        if len(holdings) < 3:
            flags.append("Portfolio has very few holdings, which can raise single-name risk.")
        if all(item["symbol"] in {"QQQ", "VGT", "NVDA", "AAPL", "MSFT", "TSLA"} for item in holdings):
            flags.append("Holdings lean heavily toward large-cap growth/technology exposure.")
        if not flags:
            flags.append("No obvious concentration red flags from the current allocation.")
        return flags

    def _build_recommendations(self, holdings: List[Dict], largest: Dict, diversification_score: float) -> List[str]:
        recommendations: List[str] = []
        if largest["weight"] > 35:
            recommendations.append(
                f"Consider trimming or offsetting {largest['symbol']} so no single position dominates the portfolio."
            )
        if diversification_score < 50:
            recommendations.append("Add exposure across different sectors or broad-market funds to improve diversification.")
        if len(holdings) < 5:
            recommendations.append("A small number of holdings can be harder to diversify; broad ETFs may reduce single-name risk.")
        if all(item["gain_loss"] >= 0 for item in holdings):
            recommendations.append("Review tax consequences before selling winners in taxable accounts.")
        if not recommendations:
            recommendations.append("Keep rebalancing periodically so the portfolio stays aligned with your risk tolerance.")
        return recommendations

    def _summary(
        self,
        largest_symbol: str,
        largest_weight: float,
        diversification_score: float,
        risk_flags: List[str],
        question: Optional[str] = None,
    ) -> str:
        text = (question or "").strip().lower()
        if "risk" in text or "risky" in text or "concentrated" in text:
            if largest_weight > 40:
                return (
                    f"Yes, there is meaningful concentration risk here because {largest_symbol} is {largest_weight}% "
                    f"of the portfolio. The diversification score is {diversification_score}/100. "
                    f"Main risk signal: {risk_flags[0]}"
                )
            return (
                f"The portfolio does not look extremely risky from concentration alone. "
                f"The largest position is {largest_symbol} at {largest_weight}%, and the diversification score is "
                f"{diversification_score}/100. Main risk signal: {risk_flags[0]}"
            )
        if any(
            phrase in text
            for phrase in [
                "suggest",
                "suugest",
                "recommend",
                "improve",
                "what should i do",
                "next step",
            ]
        ):
            suggestions = " ".join(
                self._build_recommendations_from_summary_context(largest_symbol, largest_weight, diversification_score)
            )
            return (
                f"My suggestion is to reduce concentration risk over time, especially if {largest_symbol} remains "
                f"{largest_weight}% of the portfolio. The diversification score is {diversification_score}/100. "
                f"{suggestions}"
            )
        return (
            f"The portfolio's largest position is {largest_symbol} at {largest_weight}%. "
            f"The simple diversification score is {diversification_score}/100, where higher is better."
        )

    def _build_recommendations_from_summary_context(
        self,
        largest_symbol: str,
        largest_weight: float,
        diversification_score: float,
    ) -> List[str]:
        suggestions: List[str] = []
        if largest_weight > 35:
            suggestions.append(
                f"Consider trimming or offsetting {largest_symbol} so no single position dominates the portfolio."
            )
        if diversification_score < 50:
            suggestions.append("Add exposure across different sectors or broad-market funds to improve diversification.")
        if not suggestions:
            suggestions.append("Keep rebalancing periodically so the portfolio stays aligned with your risk tolerance.")
        return suggestions[:2]
