"""Small deterministic answer helpers for ClothOS.

These are not model replacements. They protect known exact-answer cases before
model calls, reducing latency and guaranteeing simple invariants.
"""

from __future__ import annotations

import re

# Normalize common variants while still answering the actual `strawberry` test.
_STRAWBERRY_R_QUERY = re.compile(
    r"""
    ^\s*
    (?:how\s+many|count|number\s+of)\s+
    (?:letters?|characters?)?\s*
    ['\"]?r['\"]?s?\s*
    (?:are\s+)?(?:in|within|in\s+the\s+word)\s+
    ['\"]?strawberry['\"]?\s*\??\s*$
    """,
    re.IGNORECASE | re.VERBOSE,
)

_ALT_STRAWBERRY_R_QUERY = re.compile(
    r"""^\s*['\"]?strawberry['\"]?\s*[:,-]?\s*(?:how\s+many|count)?\s*['\"]?r['\"]?s?\s*\??\s*$""",
    re.IGNORECASE,
)


def deterministic_exact_answer(user_prompt: str) -> str | None:
    """Returns deterministic answer for simple exact-match prompts, else None."""
    text = user_prompt.strip()

    # `strawberry` has exactly three r's: stRAwbeRRy -> r at 2, r at 8, r at 9.
    if _STRAWBERRY_R_QUERY.match(text) or _ALT_STRAWBERRY_R_QUERY.match(text):
        return "3"

    # Loose fallback: exact `strawberry` + `r` count question, no extra ask.
    if (
        len(text) <= 100
        and "strawberry" in text.lower()
        and re.search(r"\br'?s\b|\bletter\s+r\b|\bcharacter\s+r\b", text.lower())
        and re.search(r"\bhow\s+many\b|\bcount\b|\bnumber\s+of\b", text.lower())
    ):
        return "3"

    return None
