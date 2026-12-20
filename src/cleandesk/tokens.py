"""Offline token estimates.

Tokenizers differ between models and are not all public, so cleandesk uses a simple, stable
heuristic: about four characters per token for ASCII text and one token per other character.
Treat the numbers as estimates for comparing files and for budgets, not as billing figures.
"""

from __future__ import annotations

import math


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    non_ascii = sum(1 for ch in text if ord(ch) > 0x7F)
    return math.ceil((len(text) - non_ascii) / 4 + non_ascii)


def format_tokens(n: int) -> str:
    return f"{n:,}"
