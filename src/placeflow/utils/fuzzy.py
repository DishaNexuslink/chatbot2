"""Lightweight fuzzy helpers (no external deps).

We use difflib for similarity and simple normalization (lowercase, collapse spaces).
Keep it small and easy to read.
"""

from difflib import SequenceMatcher
from typing import Iterable, Callable, Any, Optional, Tuple


def norm_text(text: str) -> str:
    """Lowercase + collapse whitespace. Safe on None."""
    if not isinstance(text, str):
        return ""
    return " ".join(text.lower().split())


def similarity(a: str, b: str) -> float:
    """Return a similarity score in [0.0, 1.0]."""
    return SequenceMatcher(None, norm_text(a), norm_text(b)).ratio()


def best_fuzzy_match(
    query: str,
    candidates: Iterable[Any],
    *,
    text_of: Callable[[Any], str],
    threshold: float = 0.9,
) -> Optional[Tuple[Any, float]]:
    """
    Return (best_candidate, score) if the best similarity >= threshold, else None.

    Args:
        query: raw query text from user.
        candidates: list/iterable of items.
        text_of: function that returns the comparison text for a candidate.
        threshold: min acceptable similarity (0.0–1.0).

    Example:
        best = best_fuzzy_match("pismo sb", places, text_of=lambda p: p["name"], threshold=0.9)
    """
    q = norm_text(query)
    if not q:
        return None

    best_item = None
    best_score = 0.0

    for item in candidates:
        try:
            cand_text = text_of(item)
        except Exception:
            continue
        score = similarity(q, cand_text)
        if score > best_score:
            best_item = item
            best_score = score

    if best_item is not None and best_score >= threshold:
        return best_item, best_score
    return None
