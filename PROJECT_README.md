# AI Finance Assistant

Democratizing financial literacy through a multi-agent AI assistant.

## Overview

This project is a submission-ready fintech education MVP built around a multi-agent assistant. It helps users:

- learn core investing concepts in simple language
- view live or fallback market snapshots
- analyze portfolio concentration and diversification
- plan financial goals based on time horizon and risk tolerance
- ask tax and retirement education questions

The app is educational by design. It is not intended to provide personalized investment, legal, or tax advice.

## Persistent User Memory

The assistant now supports lightweight per-user persistence with SQLite:

- stable usernames for repeat sessions
- saved risk tolerance and experience level
- saved portfolio holdings per user
- persisted chat history per user
- context-aware answers that can reference the user's saved portfolio and prior questions

This allows follow-up prompts such as:

- `Analyze my portfolio`
- `How diversified am I now?`
- `What tax issues should I consider if I sell some winners?`

The stored memory is still used only for educational context. The assistant should not be treated as a personalized financial advisor.

## Project Structure

The repository follows a cleaner, modular structure similar to a production-oriented solution layout:

- `src/agents/`: domain-specific agents for finance Q&A, portfolio analysis, market data, goal planning, news synthesis, and tax education
- `src/core/`: configuration loading, environment bootstrapping, and LLM setup
- `src/core/memory_store.py`: SQLite-backed user profile, portfolio, and history persistence
- `src/data/`: local financial knowledge base articles used for grounded responses
- `src/rag/`: lightweight retrieval logic over the knowledge base
- `src/utils/`: formatting helpers and shared constants
- `src/web_app/`: Streamlit application and launcher entrypoint
- `src/workflow/`: routing and orchestration for multi-agent flows
- `tests/`: unit tests and guardrail tests
- `config.yaml`: application configuration
- `pyproject.toml`: Poetry dependency and script configuration
- `requirements.txt`: existing pip-style dependency list

## AI Setup

The assistant supports two answer modes:

1. Local grounded fallback
   - uses the local knowledge base
   - requires no OpenAI key
   - works offline except for live market calls

2. OpenAI-backed grounded mode
   - activates automatically when `OPENAI_API_KEY` is present
   - still grounds answers in the local article context
   - produces more natural conversational responses

Environment variables are loaded from:

- `.env.local`
- `.env/.env`

Recommended contents:

```env
OPENAI_API_KEY=your_key_here
FINANCE_ASSISTANT_MODEL=gpt-4o-mini
```

Note: this repository already contains a `.env/` directory, so `.env/.env` is the safest place if you want to follow the current setup exactly.

## Market Data Setup

Market data is fetched with `yfinance`.

- For US tickers, try symbols like `AAPL`, `MSFT`, `SPY`, `VOO`
- For Indian tickers, try `RELIANCE`, `TCS`, `INFY`, `HDFCBANK`
- Explicit exchange suffixes like `.NS` and `.BO` are also supported

If live lookup fails, the app falls back to sample quotes for a small set of major tickers so demos do not completely break.

## Installation

### Option 1: Poetry

```bash
poetry install
```

Run the app:

```bash
poetry run run-finance-assistant
```

Run tests:

```bash
poetry run run-finance-tests
```

### Option 2: Existing virtual environment

Run the app:

```bash
./finni_venv/bin/streamlit run src/web_app/app.py
```

Run tests:

```bash
./finni_venv/bin/python -m unittest discover -s tests -p 'test_*.py'
```

## User Experience

The Streamlit app includes:

- `Assistant Chat`: multi-agent conversational entry point
- `Market Overview`: live quote lookup and quick charting
- `Portfolio Analysis`: weights, unrealized P/L, diversification score, recommendations, and save/load behavior per user
- `Goal Planner`: monthly savings targets and projection estimates
- `News & Tax`: market snapshot summaries and focused tax education
- `User Session`: a simple username-based session model with saved portfolio and history

## Architecture Summary

The workflow looks like this:

`User Query -> Workflow Router -> Specialized Agent -> Knowledge/Data Layer -> Response -> Streamlit UI`

Key design principles:

- simple agent separation rather than one overloaded class
- grounded answers before generative answers
- conservative disclaimers and educational framing
- graceful fallback behavior when market APIs or LLMs are unavailable

## Testing

The repository includes tests for:

- routing behavior
- knowledge-base retrieval
- portfolio calculations
- goal-planning calculations
- market fallback behavior
- orchestrator flows
- prompt guardrails for off-topic or identity-style prompts
- persistent memory behavior for saved profiles, portfolios, and chat history

## Next Production Steps

If you want to turn this into a stronger public-facing India-first product, the next upgrades should be:

- stronger citation and source display in responses
- explicit compliance guardrails for Indian retail users
- user accounts and saved conversation state
- cleaner data model separation with Pydantic schemas
- deployment packaging and CI
- real news APIs and richer RAG content
- better multilingual support for Indian users
