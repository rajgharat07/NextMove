"""Fast vs thinking. Default fast; only escalate when the question needs it."""

from __future__ import annotations

import re
from dataclasses import dataclass


THINKING_PATTERNS = [
    r"\bpriorit",
    r"\bwhat should (i|we) (work on|do|ship)",
    r"\bwhy\b",
    r"\band what\b",
    r"\bwhich project\b",
    r"\bsame (person|company|entity)\b",
    r"\bacross\b",
    r"\bmulti[- ]?hop\b",
    r"\bdedup",
    r"\blink(ed|ing)?\b",
    r"\bbecause\b",
    r"\bevidence\b",
    r"\bwho .+ and\b",
]

FAST_HINTS = [
    r"^who filed\b",
    r"\blatest\b",
    r"\bdue date\b",
    r"\bstatus of\b",
    r"\bdeal value\b",
    r"\bmetadata\b",
]


@dataclass(frozen=True)
class RouteDecision:
    mode: str  # fast | thinking
    reason: str
    alpha: float
    recency_bias: float
    graph_context: bool
    max_results: int


def route(question: str) -> RouteDecision:
    q = question.strip().lower()

    thinking_hits = [p for p in THINKING_PATTERNS if re.search(p, q, re.I)]
    if thinking_hits:
        return RouteDecision(
            mode="thinking",
            reason=f"matched thinking patterns: {thinking_hits[:2]}",
            alpha=0.55,
            recency_bias=0.35,
            graph_context=True,
            max_results=15,
        )

    if re.search(r"\b(latest|most recent|yesterday|this week|due)\b", q):
        return RouteDecision(
            mode="fast",
            reason="temporal / single-fact lookup",
            alpha=0.4,
            recency_bias=0.7,
            graph_context=True,
            max_results=8,
        )

    if any(re.search(p, q, re.I) for p in FAST_HINTS):
        return RouteDecision(
            mode="fast",
            reason="fast-hint pattern",
            alpha=0.5,
            recency_bias=0.3,
            graph_context=True,
            max_results=8,
        )

    return RouteDecision(
        mode="fast",
        reason="default fast",
        alpha=0.5,
        recency_bias=0.25,
        graph_context=True,
        max_results=10,
    )
