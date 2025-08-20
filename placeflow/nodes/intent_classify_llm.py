"""LLM node: classify primary and secondary intents when no place was found.

Reads:
    state.message_text
    (only called when state.place_found == False)

Writes:
    state.primary_intent : Intent
    state.secondary_intent : Optional[Intent]
"""

from __future__ import annotations

from placeflow.models.state import State
from placeflow.models.enums import Intent
from placeflow.config.settings import get_settings
from placeflow.utils.llm import llm_json
from placeflow.utils.logger import log_and_trace, get_logger

log = get_logger(__name__)


_ALLOWED = {i.value for i in Intent}


def _build_prompt(message_text: str) -> str:
    return (
        "Classify the user's message into a PRIMARY and (optional) SECONDARY intent.\n"
        "Allowed values:\n"
        '  - "memory"- \n'
        '  - "other"\n'
        '  - "chitchat"\n'
        '  - "modify"\n'
        '  - "information"\n\n'
        "Output ONLY strict JSON like:\n"
        '  {"primary_intent": "information", "secondary_intent": "other"}\n'
        "If there is no meaningful secondary intent, set it to null:\n"
        '  {"primary_intent": "chitchat", "secondary_intent": null}\n\n'
        "Do not add extra fields.\n\n"
        f"User message:\n<<<{message_text}>>>"
    )


def intent_classify_llm(state: State) -> State:
    node = "intent_classify_llm"
    settings = get_settings()

    message_text = state.message_text or ""
    prompt = _build_prompt(message_text)

    try:
        result = llm_json(
            prompt=prompt,
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            system="You are a precise classifier that outputs strict JSON with 'primary_intent' and 'secondary_intent'.",
        )
    except Exception as exc:
        # Fall back to OTHER if LLM call fails
        state.primary_intent = Intent.OTHER
        state.secondary_intent = None
        log_and_trace(state, node, f"llm_error: {exc}", level="WARNING")
        return state

    # Parse primary
    primary = None
    if isinstance(result, dict):
        p = result.get("primary_intent")
        if isinstance(p, str) and p.strip().lower() in _ALLOWED:
            primary = Intent(p.strip().lower())

    if primary is None:
        primary = Intent.OTHER  # safe default

    # Parse secondary
    secondary = None
    if isinstance(result, dict):
        s = result.get("secondary_intent")
        if isinstance(s, str) and s.strip().lower() in _ALLOWED:
            s_val = s.strip().lower()
            # avoid duplicating primary; if same, treat as None
            if s_val != primary.value:
                secondary = Intent(s_val)

    state.primary_intent = primary
    state.secondary_intent = secondary

    log_and_trace(
        state,
        node,
        "intents_set",
        primary=primary.value,
        secondary=(secondary.value if secondary else None),
    )
    return state
