"""LLM node: extract a single place mention from the user's message.

Reads:
    state.message_text

Writes:
    state.extracted_place_text : str | None
"""

from __future__ import annotations

from placeflow.models.state import State
from placeflow.config.settings import get_settings
from placeflow.utils.llm import llm_json
from placeflow.utils.logger import log_and_trace, get_logger

log = get_logger(__name__)

def _build_prompt(message_text: str) -> str:
    return (
        "Extract the single  place mentioned in the user's message \n"
        "Return ONLY strict JSON in this exact shape:\n"
        '  {"extracted_place": string | null}\n'
        "Rules:\n"
        "- Be tolerant of typos/abbreviations\n"
        "- If multiple places are mentioned, choose the most prominent or the first clear one.\n"
        "- If no place is present, return null.\n"
        "- Do not add extra fields.\n\n"
        f"User message:\n<<<{message_text}>>>"
    )


def place_extract_llm(state: State) -> State:
    node = "place_extract_llm"
    settings = get_settings()

    message_text = state.message_text or ""
    prompt = _build_prompt(message_text)

    try:
        result = llm_json(
            prompt=prompt,
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            system="You are a place extractor that outputs strict JSON.",
        )
    except Exception as exc:
        log_and_trace(state, node, f"llm_error: {exc}", level="WARNING")
        return state

    value = None
    if isinstance(result, dict):
        raw = result.get("extracted_place")
        if isinstance(raw, str) and raw.strip():
            value = raw.strip()

    state.extracted_place_text = value

    if value:
        log_and_trace(state, node, "place_text_extracted", value=value)
    else:
        log_and_trace(state, node, "no_place_text_found")

    return state
