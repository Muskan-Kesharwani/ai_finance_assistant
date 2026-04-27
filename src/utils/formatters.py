from __future__ import annotations

EDUCATIONAL_DISCLAIMER = (
    "Educational use only. This assistant provides financial education, not personalized investment, tax, or legal advice."
)


def format_currency(value: float | int | None, currency: str = "$") -> str:
    if value is None:
        return "N/A"
    return f"{currency}{value:,.2f}"
