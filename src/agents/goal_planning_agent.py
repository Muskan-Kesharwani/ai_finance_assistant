from __future__ import annotations

from typing import Dict, List

from src.core.prompts import goal_planning_system_prompt
from src.utils.formatters import EDUCATIONAL_DISCLAIMER, format_currency


class GoalPlanningAgent:
    """Builds beginner-friendly financial goal plans."""

    def plan(
        self,
        goal_name: str,
        target_amount: float,
        years: float,
        monthly_budget: float,
        risk_level: str,
    ) -> Dict:
        months = max(int(years * 12), 1)
        required_monthly = target_amount / months
        gap = monthly_budget - required_monthly
        annual_return = self._assumed_return(risk_level)
        projected_total = self._future_value_of_contributions(monthly_budget, months, annual_return)

        guidance = self._guidance(risk_level=risk_level, goal_name=goal_name, gap=gap)

        return {
            "agent": "goal_planning",
            "goal": goal_name,
            "time_horizon_years": years,
            "assumed_annual_return": annual_return,
            "required_monthly_savings": round(required_monthly, 2),
            "projected_contributions": round(projected_total, 2),
            "additional_monthly_needed": round(max(required_monthly - monthly_budget, 0), 2),
            "is_on_track": projected_total >= target_amount,
            "guidance": guidance,
            "summary": (
                f"To reach {format_currency(target_amount)} for {goal_name} in about {years:.1f} years, "
                f"you would need to save roughly {format_currency(required_monthly)} per month. "
                f"At the current contribution level, the plan projects about {format_currency(projected_total)}."
            ),
            "prompt_profile": self.system_prompt(),
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    @staticmethod
    def system_prompt() -> str:
        return goal_planning_system_prompt()

    def _assumed_return(self, risk_level: str) -> float:
        normalized = (risk_level or "moderate").strip().lower()
        if normalized == "conservative":
            return 0.03
        if normalized == "aggressive":
            return 0.08
        return 0.06

    def _future_value_of_contributions(self, monthly_budget: float, months: int, annual_return: float) -> float:
        monthly_rate = annual_return / 12
        if monthly_rate == 0:
            return monthly_budget * months
        return monthly_budget * (((1 + monthly_rate) ** months - 1) / monthly_rate)

    def _guidance(self, risk_level: str, goal_name: str, gap: float) -> List[str]:
        normalized = (risk_level or "moderate").strip().lower()
        tips = [
            "Start with an emergency fund before taking meaningful market risk.",
            "Review progress monthly and increase contributions when income rises.",
            "Use diversified funds rather than concentrating in a few single stocks.",
        ]
        if normalized == "conservative":
            tips.append(
                f"For a conservative {goal_name} plan, prioritize high-quality savings or bond-heavy allocations."
            )
        elif normalized == "aggressive":
            tips.append(
                f"For an aggressive {goal_name} plan, expect higher volatility and keep a long-term mindset."
            )
        else:
            tips.append(
                f"For a moderate {goal_name} plan, balance growth assets with some stability to reduce drawdowns."
            )

        if gap < 0:
            tips.append("At the current monthly budget, the plan is short of target, so extend the timeline or raise savings.")
        else:
            tips.append("At the current monthly budget, the plan is close to target if contributions stay consistent.")
        return tips
