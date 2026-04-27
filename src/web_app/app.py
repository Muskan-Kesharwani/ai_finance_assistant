from __future__ import annotations

import os
import sys
from typing import Dict, List

import altair as alt
import pandas as pd
import streamlit as st

current_file = os.path.abspath(__file__)
web_app_dir = os.path.dirname(current_file)
src_dir = os.path.dirname(web_app_dir)
project_root = os.path.dirname(src_dir)
sys.path.append(project_root)

from src.core.config import load_config
from src.workflow.orchestrator import ConversationState, FinanceAssistantOrchestrator
from src.utils.formatters import format_currency


config = load_config(os.path.join(os.path.dirname(src_dir), "config.yaml"))
st.set_page_config(page_title=config.app_name, layout="wide")
st.title(config.app_name)
st.caption("Democratizing financial literacy through a multi-agent AI assistant.")


if "orchestrator" not in st.session_state:
    st.session_state.orchestrator = FinanceAssistantOrchestrator()
if "active_username" not in st.session_state:
    st.session_state.active_username = "demo_user"
if "loaded_username" not in st.session_state:
    st.session_state.loaded_username = None
if "conversation_state" not in st.session_state:
    st.session_state.conversation_state = ConversationState()
if "chat_results" not in st.session_state:
    st.session_state.chat_results = []


def parse_holdings(raw_text: str) -> List[Dict]:
    holdings: List[Dict] = []
    for line in raw_text.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 4:
            raise ValueError("Each line must follow `SYMBOL,shares,cost_basis,current_price`.")
        symbol, shares, cost_basis, current_price = parts
        holdings.append(
            {
                "symbol": symbol,
                "shares": float(shares),
                "cost_basis": float(cost_basis),
                "current_price": float(current_price),
            }
        )
    return holdings


def load_user_state(username: str) -> None:
    normalized = (username or "").strip().lower() or "demo_user"
    st.session_state.active_username = normalized
    st.session_state.loaded_username = normalized
    st.session_state.conversation_state = st.session_state.orchestrator.load_state_for_user(normalized)
    st.session_state.chat_results = []


if st.session_state.loaded_username != st.session_state.active_username:
    load_user_state(st.session_state.active_username)


with st.sidebar:
    st.subheader("User Session")
    username = st.text_input("Username", value=st.session_state.active_username, help="Use a stable username to load your saved portfolio and chat history.")
    if username.strip().lower() != st.session_state.active_username:
        load_user_state(username)

    default_risk = st.session_state.conversation_state.user_profile.get("risk_level", "moderate")
    risk_index = ["conservative", "moderate", "aggressive"].index(default_risk) if default_risk in {"conservative", "moderate", "aggressive"} else 1
    st.session_state.conversation_state.user_profile["risk_level"] = st.selectbox(
        "Risk tolerance", ["conservative", "moderate", "aggressive"], index=risk_index
    )

    default_experience = st.session_state.conversation_state.user_profile.get("experience", "beginner")
    experience_index = ["beginner", "intermediate", "advanced"].index(default_experience) if default_experience in {"beginner", "intermediate", "advanced"} else 0
    st.session_state.conversation_state.user_profile["experience"] = st.selectbox(
        "Experience level", ["beginner", "intermediate", "advanced"], index=experience_index
    )
    st.session_state.conversation_state.user_profile["username"] = st.session_state.active_username
    st.session_state.orchestrator.save_user_profile(
        st.session_state.active_username,
        risk_level=st.session_state.conversation_state.user_profile["risk_level"],
        experience=st.session_state.conversation_state.user_profile["experience"],
    )

    saved_holdings = st.session_state.orchestrator.load_portfolio(st.session_state.active_username)
    st.caption(f"Signed in as `{st.session_state.active_username}`")
    st.caption(f"Saved holdings: {len(saved_holdings)}")
    st.info("This app provides education and analysis support, not personalized financial advice.")
    st.caption(
        "LLM mode: OpenAI enabled via `.env`."
        if config.openai_enabled
        else "LLM mode: local-only fallback. Add `OPENAI_API_KEY` to `.env` to enable richer answers."
    )
    st.caption("India tip: you can try NSE-style symbols like `RELIANCE`, `TCS`, `INFY`, or explicit suffixes like `RELIANCE.NS`.")
    st.write("Available agents")
    for agent in st.session_state.orchestrator.router.available_agents():
        st.caption(f"- {agent}")


tab_chat, tab_market, tab_portfolio, tab_goals, tab_news_tax = st.tabs(
    ["Assistant Chat", "Market Overview", "Portfolio Analysis", "Goal Planner", "News & Tax"]
)

with tab_chat:
    st.subheader("Multi-Agent Assistant")
    st.caption("Ask a finance question below. Saved history and portfolio context are loaded for the active user.")

    assistant_index = 0
    for item in st.session_state.conversation_state.history:
        with st.chat_message(item["role"]):
            st.write(item["content"])
            if item["role"] == "assistant" and assistant_index < len(st.session_state.chat_results):
                result = st.session_state.chat_results[assistant_index]
                assistant_index += 1
                st.caption(f"Handled by `{result['agent']}` via {result['route_reason']}.")
                if result.get("sources"):
                    st.write("Sources")
                    st.dataframe(pd.DataFrame(result["sources"]), use_container_width=True, hide_index=True)
                if result.get("disclaimer"):
                    st.caption(result["disclaimer"])

    prompt = st.chat_input(
        "Ask about investing, portfolios, goals, taxes, or use questions like 'How diversified am I now?'"
    )
    if prompt:
        result = st.session_state.orchestrator.handle_query(
            prompt,
            st.session_state.conversation_state,
            username=st.session_state.active_username,
        )
        st.session_state.chat_results.append(result)
        st.rerun()

with tab_market:
    st.subheader("Real-Time Market Data")
    symbols = st.text_input("Symbols", "AAPL,MSFT,SPY")
    if st.button("Fetch Market Snapshot", use_container_width=True):
        overview = st.session_state.orchestrator.market_agent.get_market_overview(
            [item.strip().upper() for item in symbols.split(",") if item.strip()]
        )
        if overview:
            frame = pd.DataFrame(overview)[["symbol", "name", "price", "change_percent", "market_cap", "summary"]]
            if len(overview) == 1:
                quote = overview[0]
                col1, col2, col3 = st.columns(3)
                col1.metric("Ticker", quote["symbol"])
                col2.metric("Price", f"{quote['price']} {quote['currency']}" if quote["price"] is not None else "N/A")
                col3.metric(
                    "Daily Change",
                    f"{quote['change_percent']}%" if quote["change_percent"] is not None else "N/A",
                )
                st.write(quote["name"])
                st.write(quote["summary"])
            st.dataframe(frame, use_container_width=True)
            chart = (
                alt.Chart(frame)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
                .encode(
                    x=alt.X("symbol:N", title="Ticker"),
                    y=alt.Y("change_percent:Q", title="Daily Change %"),
                    color=alt.condition(
                        alt.datum.change_percent >= 0,
                        alt.value("#157f3b"),
                        alt.value("#b42318"),
                    ),
                    tooltip=["symbol", "price", "change_percent"],
                )
            )
            st.altair_chart(chart, use_container_width=True)
        else:
            st.warning("No market data could be fetched for the requested symbols.")

with tab_portfolio:
    st.subheader("Portfolio Analysis")
    st.caption("Enter one holding per line as `SYMBOL,shares,cost_basis,current_price`.")
    saved_holdings = st.session_state.orchestrator.load_portfolio(st.session_state.active_username)
    default_holdings = "AAPL,10,170,190\nVOO,8,430,480\nMSFT,4,380,420"
    portfolio_seed = (
        "\n".join(
            f"{item['symbol']},{item['shares']},{item['cost_basis']},{item['current_price']}"
            for item in saved_holdings
        )
        if saved_holdings
        else default_holdings
    )
    raw_holdings = st.text_area("Portfolio input", portfolio_seed, height=160)
    if st.button("Analyze And Save Portfolio", use_container_width=True):
        try:
            parsed_holdings = parse_holdings(raw_holdings)
            st.session_state.orchestrator.save_portfolio(st.session_state.active_username, parsed_holdings)
            portfolio = st.session_state.orchestrator.portfolio_agent.analyze(parsed_holdings)
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Value", format_currency(portfolio["total_value"]))
            col2.metric("Largest Position", portfolio["largest_position"])
            col3.metric("Diversification Score", f"{portfolio['diversification_score']}/100")
            col4, col5 = st.columns(2)
            col4.metric("Unrealized Gain/Loss", format_currency(portfolio["total_gain_loss"]))
            col5.metric(
                "Portfolio Return",
                "N/A" if portfolio["total_return_percent"] is None else f"{portfolio['total_return_percent']}%",
            )
            st.success(f"Saved portfolio for `{st.session_state.active_username}`.")
            st.write(portfolio["summary"])
            holdings_frame = pd.DataFrame(portfolio["holdings"])
            st.dataframe(holdings_frame, use_container_width=True)
            donut = (
                alt.Chart(holdings_frame)
                .mark_arc(innerRadius=60)
                .encode(theta="weight:Q", color="symbol:N", tooltip=["symbol", "weight", "value"])
            )
            st.altair_chart(donut, use_container_width=True)
            st.write("Risk Flags")
            for flag in portfolio["risk_flags"]:
                st.caption(f"- {flag}")
            st.write("Recommendations")
            for recommendation in portfolio["recommendations"]:
                st.caption(f"- {recommendation}")
        except Exception as exc:
            st.error(str(exc))

    if saved_holdings:
        st.write("Saved Portfolio")
        st.dataframe(pd.DataFrame(saved_holdings), use_container_width=True, hide_index=True)

with tab_goals:
    st.subheader("Goal Planning")
    col1, col2 = st.columns(2)
    goal_name = col1.text_input("Goal", "House down payment")
    target_amount = col1.number_input("Target amount", min_value=1000.0, value=50000.0, step=1000.0)
    years = col2.number_input("Years to goal", min_value=0.5, value=5.0, step=0.5)
    monthly_budget = col2.number_input("Monthly contribution", min_value=100.0, value=900.0, step=50.0)
    if st.button("Build Plan", use_container_width=True):
        result = st.session_state.orchestrator.goal_agent.plan(
            goal_name=goal_name,
            target_amount=target_amount,
            years=years,
            monthly_budget=monthly_budget,
            risk_level=st.session_state.conversation_state.user_profile["risk_level"],
        )
        st.write(result["summary"])
        st.metric("Required Monthly Savings", format_currency(result["required_monthly_savings"]))
        st.metric("Projected Contributions", format_currency(result["projected_contributions"]))
        st.metric("Additional Monthly Needed", format_currency(result["additional_monthly_needed"]))
        for tip in result["guidance"]:
            st.caption(f"- {tip}")

with tab_news_tax:
    left, right = st.columns(2)

    with left:
        st.subheader("News Synthesizer")
        news_symbols = st.text_input("Symbols for news brief", "AAPL,MSFT,NVDA")
        if st.button("Generate Market Brief", use_container_width=True):
            brief = st.session_state.orchestrator.news_agent.summarize(
                [item.strip().upper() for item in news_symbols.split(",") if item.strip()]
            )
            st.write(brief["summary"])
            for item in brief.get("items", []):
                st.caption(f"- {item}")

    with right:
        st.subheader("Tax Education")
        tax_prompt = st.text_area("Ask a tax question", "How does tax loss harvesting work?")
        if st.button("Explain Tax Topic", use_container_width=True):
            tax_result = st.session_state.orchestrator.tax_agent.explain(
                tax_prompt,
                user_context=st.session_state.orchestrator.memory_store.build_user_context(
                    st.session_state.active_username
                ),
            )
            st.write(tax_result["answer"])
            if tax_result.get("sources"):
                st.dataframe(pd.DataFrame(tax_result["sources"]), use_container_width=True, hide_index=True)
            st.caption(tax_result.get("disclaimer", ""))
