"""Abbreviation mapping and simple normalizers.

- You can edit FULL_TO_SHORT below.
- SHORT_TO_FULL is derived automatically.
- normalize_variants(text) returns a small set of normalized forms:
    { original_norm, full→short, short→full }
"""

from __future__ import annotations

import re
from typing import Dict, Set

# === Your mapping (edit as needed) ===========================================
FULL_TO_SHORT: Dict[str, str] = {
    "state beach": "sb",
    "state park": "sp",
    "state recreation area": "sra",
    "state historic park": "shp",
    "state natural reserve": "snr",
    "state vehicular recreation area": "svra",
    "water craft": "wc",
}
# =============================================================================

# Derived reverse map
SHORT_TO_FULL: Dict[str, str] = {v: k for k, v in FULL_TO_SHORT.items()}


def _norm(text: str) -> str:
    """Lowercase + collapse whitespace."""
    return " ".join(str(text).lower().split()) if text else ""


def _regex_phrase(phrase: str) -> re.Pattern:
    """
    Build a regex for a multi-word phrase with flexible spacing and word boundaries.
    Example: "state beach" -> r'\bstate\s+beach\b'
    """
    parts = [re.escape(p) for p in phrase.split()]
    return re.compile(r"\b" + r"\s+".join(parts) + r"\b", flags=re.IGNORECASE)


def _apply_full_to_short(text: str) -> str:
    """Replace full phrases with their abbreviations."""
    if not text:
        return text
    out = text
    # Longer phrases first to avoid partial overlaps
    for full in sorted(FULL_TO_SHORT.keys(), key=lambda s: len(s), reverse=True):
        pat = _regex_phrase(full)
        out = pat.sub(FULL_TO_SHORT[full], out)
    return out


def _apply_short_to_full(text: str) -> str:
    """Expand short tokens like 'sb' -> 'state beach' (word-boundary aware)."""
    if not text:
        return text
    out = " " + text + " "  # pad to make word-boundary regex simpler
    for short, full in SHORT_TO_FULL.items():
        # \bshort\b with optional trailing punctuation
        pat = re.compile(rf"\b{re.escape(short)}\b", flags=re.IGNORECASE)
        out = pat.sub(full, out)
    return out.strip()


def normalize_variants(text: str) -> Set[str]:
    """
    Return a set with up to 3 normalized forms:
      - original normalized
      - after full→short
      - after short→full
    """
    if not isinstance(text, str) or not text.strip():
        return set()

    orig = _norm(text)
    to_short = _norm(_apply_full_to_short(text))
    to_full = _norm(_apply_short_to_full(text))

    variants = {orig}
    if to_short and to_short != orig:
        variants.add(to_short)
    if to_full and to_full != orig:
        variants.add(to_full)
    return variants
