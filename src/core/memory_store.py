from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional


class UserMemoryStore:
    """Persists lightweight user profiles, portfolio holdings, and chat history."""

    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    risk_level TEXT DEFAULT 'moderate',
                    experience TEXT DEFAULT 'beginner',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS portfolio_holdings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    shares REAL NOT NULL,
                    cost_basis REAL NOT NULL DEFAULT 0,
                    current_price REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );
                """
            )

    def get_or_create_user(self, username: str) -> Dict:
        normalized = (username or "").strip().lower()
        if not normalized:
            raise ValueError("A username is required to persist user memory.")

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO users (username)
                VALUES (?)
                ON CONFLICT(username) DO NOTHING
                """,
                (normalized,),
            )
            row = connection.execute(
                "SELECT id, username, risk_level, experience FROM users WHERE username = ?",
                (normalized,),
            ).fetchone()
        return dict(row) if row else {}

    def update_user_profile(self, username: str, risk_level: str, experience: str) -> Dict:
        user = self.get_or_create_user(username)
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE users
                SET risk_level = ?, experience = ?, updated_at = CURRENT_TIMESTAMP
                WHERE username = ?
                """,
                (risk_level, experience, user["username"]),
            )
            row = connection.execute(
                "SELECT id, username, risk_level, experience FROM users WHERE username = ?",
                (user["username"],),
            ).fetchone()
        return dict(row) if row else user

    def load_user_profile(self, username: str) -> Dict[str, str]:
        user = self.get_or_create_user(username)
        return {
            "username": user["username"],
            "risk_level": user.get("risk_level") or "moderate",
            "experience": user.get("experience") or "beginner",
        }

    def save_message(self, username: str, role: str, content: str) -> None:
        user = self.get_or_create_user(username)
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
                (user["id"], role, content),
            )

    def load_messages(self, username: str, limit: int = 50) -> List[Dict[str, str]]:
        user = self.get_or_create_user(username)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT role, content
                FROM messages
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user["id"], limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def replace_portfolio(self, username: str, holdings: List[Dict]) -> None:
        user = self.get_or_create_user(username)
        with self._connect() as connection:
            connection.execute("DELETE FROM portfolio_holdings WHERE user_id = ?", (user["id"],))
            connection.executemany(
                """
                INSERT INTO portfolio_holdings (user_id, symbol, shares, cost_basis, current_price)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        user["id"],
                        str(holding.get("symbol", "")).strip().upper(),
                        float(holding.get("shares", 0) or 0),
                        float(holding.get("cost_basis", holding.get("purchase_price", 0)) or 0),
                        float(holding.get("current_price")) if holding.get("current_price") is not None else None,
                    )
                    for holding in holdings
                ],
            )

    def load_portfolio(self, username: str) -> List[Dict]:
        user = self.get_or_create_user(username)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT symbol, shares, cost_basis, current_price
                FROM portfolio_holdings
                WHERE user_id = ?
                ORDER BY symbol
                """,
                (user["id"],),
            ).fetchall()
        return [dict(row) for row in rows]

    def build_user_context(self, username: str, message_limit: int = 6) -> str:
        profile = self.load_user_profile(username)
        holdings = self.load_portfolio(username)
        messages = self.load_messages(username, limit=message_limit)

        parts: List[str] = [
            f"User profile: risk level {profile['risk_level']}, experience {profile['experience']}."
        ]

        if holdings:
            formatted_holdings = ", ".join(
                f"{item['symbol']} ({item['shares']} shares, cost basis {item['cost_basis']}, current price {item['current_price']})"
                for item in holdings[:8]
            )
            parts.append(f"Saved portfolio: {formatted_holdings}.")
        else:
            parts.append("Saved portfolio: none.")

        user_messages = [item["content"] for item in messages if item["role"] == "user"][-3:]
        if user_messages:
            parts.append("Recent questions: " + " | ".join(user_messages) + ".")

        return " ".join(parts)
