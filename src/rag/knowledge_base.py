from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional


STOP_WORDS = {
    "are",
    "what",
    "who",
    "is",
    "a",
    "an",
    "the",
    "how",
    "does",
    "do",
    "to",
    "about",
    "me",
    "tell",
    "in",
    "on",
    "of",
    "for",
    "with",
    "and",
    "or",
    "should",
    "i",
    "you",
    "your",
    "yours",
    "we",
    "our",
    "ours",
    "they",
    "them",
    "their",
    "this",
    "that",
    "these",
    "those",
    "can",
    "could",
    "would",
    "please",
    "hey",
    "hi",
    "hello",
}


class KnowledgeBase:
    """Local retrieval layer for grounded financial education answers."""

    def __init__(self, data_path: str | None = None):
        if data_path is None:
            current_file = os.path.abspath(__file__)
            current_dir = os.path.dirname(current_file)
            src_dir = os.path.dirname(current_dir)
            data_path = os.path.join(src_dir, "data", "finance_articles.json")

        self.data_path = os.path.abspath(data_path)
        self.articles = self._load_articles()

    def _load_articles(self) -> List[Dict]:
        try:
            with open(self.data_path, "r", encoding="utf-8") as handle:
                content = handle.read().strip()
                if not content:
                    return []
                return json.loads(content)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _clean_text(self, text: str) -> str:
        return re.sub(r"[^\w\s]", " ", text.lower())

    def _tokenize(self, text: str) -> List[str]:
        return [
            token
            for token in self._clean_text(text).split()
            if len(token) > 2 and token not in STOP_WORDS
        ]

    def search(self, query: str, max_results: int = 3, category: Optional[str] = None) -> List[Dict]:
        if not self.articles:
            return []

        query_tokens = set(self._tokenize(query))
        if not query_tokens:
            return []

        scored: List[tuple[float, Dict]] = []
        for article in self.articles:
            if category and article.get("category") != category:
                continue
            title_tokens = set(self._tokenize(article.get("title", "")))
            content_tokens = set(self._tokenize(article.get("content", "")))
            category_tokens = set(self._tokenize(article.get("category", "")))

            title_matches = len(query_tokens & title_tokens)
            content_matches = len(query_tokens & content_tokens)
            category_matches = len(query_tokens & category_tokens)
            score = (title_matches * 6) + (content_matches * 2) + (category_matches * 4)

            if score > 0:
                scored.append((score, article))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [article for _, article in scored[:max_results]]

    def format_sources(self, articles: List[Dict]) -> List[Dict]:
        return [
            {
                "id": article.get("id"),
                "title": article.get("title"),
                "category": article.get("category"),
            }
            for article in articles
        ]

    def get_all_categories(self) -> List[str]:
        return sorted({article.get("category", "") for article in self.articles if article.get("category")})
