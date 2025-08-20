"""Assign category for a validated place using the configured lists.

Reads:
    state.place_found
    state.canonical_place

Writes:
    state.category  # Enum or string label: "Hearst castle booking" | "Camping reservation" | None
"""

from __future__ import annotations

from placeflow.models.state import State
from placeflow.config.categories import get_category_for_place
from placeflow.utils.logger import log_and_trace, get_logger

log = get_logger(__name__)


def _label(cat) -> str | None:
    """Return a plain string label from an Enum or string; else None."""
    if cat is None:
        return None
    # Enum -> .value
    val = getattr(cat, "value", None)
    if isinstance(val, str):
        return val
    # already a string (or something stringy)
    try:
        s = str(cat)
        return s if s else None
    except Exception:
        return None


def category_assign(state: State) -> State:
    node = "category_assign"

    if not state.place_found or not state.canonical_place:
        log_and_trace(state, node, "no_place_to_categorize")
        return state

    cat_obj = get_category_for_place(state.canonical_place)  # may be Enum or None
    state.category = cat_obj

    label = _label(cat_obj)
    if label in ("Hearst castle booking", "Camping reservation"):
        log_and_trace(state, node, "category_set", value=label)
    else:
        state.errors.append("No category matched for the selected place.")
        log_and_trace(
            state,
            node,
            "no_category_for_place",
            place=state.canonical_place.get("name", ""),
        )

    return state
