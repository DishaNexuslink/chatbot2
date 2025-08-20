"""Gate node: check for missing fields and stop the flow for UI prompts.

Reads:
    state.missing_fields
    state.ui_requirements

Writes:
    (no changes; only logs/trace)
"""

from __future__ import annotations

from placeflow.models.state import State
from placeflow.utils.logger import log_and_trace, get_logger

log = get_logger(__name__)


def missing_fields_gate(state: State) -> State:
    node = "missing_fields_gate"

    if state.missing_fields:
        log_and_trace(
            state,
            node,
            "needs_user_input",
            missing=state.missing_fields,
            ui=state.ui_requirements,
        )
    else:
        log_and_trace(state, node, "no_missing_fields")
    return state
