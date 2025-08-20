"""Place-first pipeline (simple graph runner).

Execution order:
  1) place_extract_llm         -> extracts place text from message
  2) place_validate            -> exact/fuzzy match against places list
     - if place_found == False -> intent_classify_llm -> END
  3) category_assign           -> map place -> category
     - if category is None     -> END
  4) payload_builder           -> fill payload (StartDate + Seats/Night)
  5) missing_fields_gate       -> log whether UI must ask more inputs -> END
"""

from __future__ import annotations

from typing import Dict, Any

from placeflow.models.state import State
from placeflow.utils.logger import configure_logging, log_and_trace, get_logger

# nodes
from placeflow.nodes.place_extraction_llm import place_extract_llm
from placeflow.nodes.place_validate import place_validate
from placeflow.nodes.intent_classify_llm import intent_classify_llm
from placeflow.nodes.category_assign import category_assign
from placeflow.nodes.payload_builder import payload_builder
from placeflow.nodes.missing_fields_gate import missing_fields_gate

log = get_logger(__name__)


def run_place_first(message_text: str) -> State:
    """Run the place-first flow for one user message and return the final State."""
    # ensure logging is configured by the caller once per process; safe if repeated
    configure_logging()

    state = State(message_text=message_text)

    # 1) Extract a place mention (LLM)
    state = place_extract_llm(state)

    # 2) Validate against places list (exact + fuzzy + abbreviations)
    state = place_validate(state)

    # Branch: no place -> classify intent and finish
    if state.place_found is False:
        state = intent_classify_llm(state)
        log_and_trace(state, "place_first", "end_no_place_intent")
        return state

    # 3) Assign category for the place
    state = category_assign(state)
    if not state.category:
        log_and_trace(state, "place_first", "end_no_category")
        return state

    # 4) Build payload (extract StartDate + Seats/Night via LLM)
    state = payload_builder(state)

    # 5) Gate: if fields are missing, UI will ask; else we’re ready for backend
    state = missing_fields_gate(state)
    log_and_trace(state, "place_first", "end_payload_ready_or_missing")

    return state


def run_to_dict(message_text: str) -> Dict[str, Any]:
    """Helper: run the flow and return a plain dict (handy for printing/JSON)."""
    return run_place_first(message_text).to_dict()
