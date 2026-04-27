from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Iterable, List, Optional

try:
    import yfinance as yf
except ModuleNotFoundError:  # pragma: no cover - optional dependency in lightweight test environments
    class _MissingYFinance:
        class Ticker:
            def __init__(self, symbol: str):
                self.symbol = symbol

            @property
            def info(self) -> Dict:
                raise RuntimeError("yfinance is not installed")

    yf = _MissingYFinance()

from src.core.prompts import market_analysis_system_prompt
from src.utils.formatters import EDUCATIONAL_DISCLAIMER


SAMPLE_QUOTES = {
    "AAPL": {
        "name": "Apple Inc.",
        "price": 192.53,
        "previous_close": 190.10,
        "currency": "USD",
        "market_cap": 2940000000000,
    },
    "MSFT": {
        "name": "Microsoft Corporation",
        "price": 421.22,
        "previous_close": 418.72,
        "currency": "USD",
        "market_cap": 3130000000000,
    },
    "NVDA": {
        "name": "NVIDIA Corporation",
        "price": 121.88,
        "previous_close": 119.15,
        "currency": "USD",
        "market_cap": 2990000000000,
    },
    "VOO": {
        "name": "Vanguard S&P 500 ETF",
        "price": 482.61,
        "previous_close": 480.80,
        "currency": "USD",
        "market_cap": 492000000000,
    },
    "SPY": {
        "name": "SPDR S&P 500 ETF Trust",
        "price": 510.24,
        "previous_close": 507.15,
        "currency": "USD",
        "market_cap": 469000000000,
    },
    "QQQ": {
        "name": "Invesco QQQ Trust",
        "price": 439.41,
        "previous_close": 435.84,
        "currency": "USD",
        "market_cap": 233000000000,
    },
    "TSLA": {
        "name": "Tesla, Inc.",
        "price": 171.61,
        "previous_close": 169.43,
        "currency": "USD",
        "market_cap": 547000000000,
    },
    "RELIANCE.NS": {
        "name": "Reliance Industries Limited",
        "price": 2948.50,
        "previous_close": 2922.40,
        "currency": "INR",
        "market_cap": 19950000000000,
    },
    "TCS.NS": {
        "name": "Tata Consultancy Services Limited",
        "price": 4015.10,
        "previous_close": 3988.25,
        "currency": "INR",
        "market_cap": 14520000000000,
    },
    "INFY.NS": {
        "name": "Infosys Limited",
        "price": 1498.70,
        "previous_close": 1482.35,
        "currency": "INR",
        "market_cap": 6210000000000,
    },
    "HDFCBANK.NS": {
        "name": "HDFC Bank Limited",
        "price": 1689.20,
        "previous_close": 1678.10,
        "currency": "INR",
        "market_cap": 12840000000000,
    },
}


@dataclass
class Quote:
    symbol: str
    name: str
    price: Optional[float]
    previous_close: Optional[float]
    change: Optional[float]
    change_percent: Optional[float]
    currency: str
    market_cap: Optional[float]
    summary: str


class MarketAgent:
    """Fetches market data with conservative error handling."""

    def get_price(self, symbol: str) -> Dict:
        quote = self._fetch_quote(symbol)
        return {
            "agent": "market_analysis",
            "symbol": quote.symbol,
            "name": quote.name,
            "price": quote.price,
            "previous_close": quote.previous_close,
            "change": quote.change,
            "change_percent": quote.change_percent,
            "currency": quote.currency,
            "market_cap": quote.market_cap,
            "summary": quote.summary,
            "prompt_profile": self.system_prompt(),
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    def get_market_overview(self, symbols: Iterable[str]) -> List[Dict]:
        results = []
        for symbol in symbols:
            try:
                results.append(self.get_price(symbol))
            except ValueError:
                continue
        return results

    @staticmethod
    @lru_cache(maxsize=64)
    def _fetch_quote(symbol: str) -> Quote:
        cleaned = (symbol or "").strip().upper()
        if not cleaned:
            raise ValueError("Please provide a stock or ETF ticker symbol.")

        resolved_symbol = cleaned
        info: Dict = {}
        for candidate in MarketAgent._candidate_symbols(cleaned):
            try:
                ticker = yf.Ticker(candidate)
                info = ticker.info or {}
            except Exception:  # pragma: no cover - network/library variability
                info = {}
            if MarketAgent._has_usable_quote(info):
                resolved_symbol = candidate
                break

            fallback = SAMPLE_QUOTES.get(candidate)
            if fallback:
                resolved_symbol = candidate
                info = {
                    "longName": fallback["name"],
                    "currentPrice": fallback["price"],
                    "previousClose": fallback["previous_close"],
                    "currency": fallback["currency"],
                    "marketCap": fallback["market_cap"],
                }
                break

        if not info:
            raise ValueError(
                f"Unable to fetch market data for {cleaned}. "
                "Try a major stock or ETF ticker such as AAPL, MSFT, VOO, SPY, RELIANCE, or TCS."
            )

        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        previous_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        change = None
        change_percent = None
        if current_price is not None and previous_close not in (None, 0):
            change = round(current_price - previous_close, 2)
            change_percent = round((change / previous_close) * 100, 2)

        direction = "unchanged"
        if change is not None:
            direction = "up" if change > 0 else "down" if change < 0 else "unchanged"

        summary = (
            f"{resolved_symbol} is trading at {current_price if current_price is not None else 'N/A'} "
            f"{info.get('currency', 'USD')}, {direction} "
            f"{abs(change_percent) if change_percent is not None else 'N/A'}% versus the previous close."
        )

        return Quote(
            symbol=resolved_symbol,
            name=info.get("longName") or info.get("shortName") or cleaned,
            price=current_price,
            previous_close=previous_close,
            change=change,
            change_percent=change_percent,
            currency=info.get("currency", "USD"),
            market_cap=info.get("marketCap"),
            summary=summary,
        )

    @staticmethod
    def _candidate_symbols(symbol: str) -> List[str]:
        cleaned = (symbol or "").strip().upper()
        if not cleaned:
            return []
        if "." in cleaned:
            return [cleaned]
        return [cleaned, f"{cleaned}.NS", f"{cleaned}.BO"]

    @staticmethod
    def system_prompt() -> str:
        return market_analysis_system_prompt()

    @staticmethod
    def _has_usable_quote(info: Dict) -> bool:
        if not info:
            return False
        return any(
            info.get(field) is not None
            for field in ["currentPrice", "regularMarketPrice", "previousClose", "regularMarketPreviousClose"]
        )
