"""Build the booking payload in the exact shapes requested.

Hearst castle booking  → {"CategoryName":"Hearst castle booking","StartDate":"YYYY-MM-DD"|null,"Seats":int|null}
Camping reservation    → {"Night":int|null,"PlaceName":"<Canonical Place>","StartDate":"YYYY-MM-DD"|null}

Reads:
    state.message_text
    state.canonical_place
    state.category

Writes:
    state.payload
    state.missing_fields
    state.ui_requirements
"""

from __future__ import annotations

from datetime import date
from typing import Optional, Dict, Any

from placeflow.models.state import State
from placeflow.models.enums import Category
from placeflow.config.settings import get_settings
from placeflow.utils.llm import llm_json
from placeflow.utils.logger import log_and_trace, get_logger

log = get_logger(__name__)


def _prompt_hearst(msg: str, today_iso: str) -> str:
    return (
        "Extract booking details for the category: 'Hearst castle booking'.\n"
        f"Today is {today_iso} in timezone Asia/Kolkata.\n"
        "Output ONLY strict JSON with this exact shape (field names are case-sensitive):\n"
        '  {"StartDate": "YYYY-MM-DD" | null, "Seats": int | null}\n'
        "Rules:\n"
        "1) Convert relative dates using the given 'today'.\n"
        "2) If a value is missing or ambiguous, set it to null.\n"
        "3) 'Seats' is the number of people/tickets.\n"
        "4) Do not add extra fields.\n\n"
        f"User message:\n<<<{msg}>>>"
    )


def _prompt_camping(msg: str, today_iso: str) -> str:
    return (
        "Extract booking details for the category: 'Camping reservation'.\n"
        f"Today is {today_iso} in timezone Asia/Kolkata.\n"
        "Output ONLY strict JSON with this exact shape (field names are case-sensitive):\n"
        '  {"StartDate": "YYYY-MM-DD" | null, "Night": int | null}\n'
        "Rules:\n"
        "1) Convert relative dates using the given 'today'.\n"
        "2) If a value is missing or ambiguous, set it to null.\n"
        "3) 'Night' is the number of nights to stay.\n"
        "4) Do not add extra fields.\n\n"
        f"User message:\n<<<{msg}>>>"
    )


def _safe_int(value: Any) -> Optional[int]:
    try:
        if value is None:
            return None
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            return int(value)
        if isinstance(value, str) and value.strip().isdigit():
            return int(value.strip())
    except Exception:
        return None
    return None


def payload_builder(state: State) -> State:
    node = "payload_builder"
    settings = get_settings()

    # guard: need a place and category first
    if not state.canonical_place or not state.category:
        log_and_trace(state, node, "skip_no_place_or_category")
        return state

    msg = state.message_text or ""
    today_iso = date.today().strftime("%Y-%m-%d")

    # initialize payload to the exact target shape per category
    if state.category == Category.HEARST_CASTLE_BOOKING:
        payload: Dict[str, Any] = {
            "CategoryName": Category.HEARST_CASTLE_BOOKING.value,
            "StartDate": None,
            "Seats": None,
        }
        prompt = _prompt_hearst(msg, today_iso)
        # ask LLM for StartDate + Seats
        result: Dict[str, Any] | None = None
        try:
            result = llm_json(
                prompt=prompt,
                model=settings.llm_model,
                temperature=settings.llm_temperature,
                system="You are a precise extractor that outputs strict JSON.",
            )
        except Exception as exc:
            log_and_trace(state, node, f"llm_error: {exc}", level="WARNING")

        if isinstance(result, dict):
            raw_date = result.get("StartDate")
            if isinstance(raw_date, str) and raw_date.strip():
                payload["StartDate"] = raw_date.strip()
            payload["Seats"] = _safe_int(result.get("Seats"))

        state.payload = payload

        # compute missing fields and ui requirements
        state.missing_fields = []
        state.ui_requirements = {"need_date": False, "need_seats": False, "need_night": False}

        if not payload.get("StartDate"):
            state.missing_fields.append("StartDate")
            state.ui_requirements["need_date"] = True
        if payload.get("Seats") in (None, ""):
            state.missing_fields.append("Seats")
            state.ui_requirements["need_seats"] = True

        log_and_trace(
            state,
            node,
            "payload_updated",
            CategoryName=payload["CategoryName"],
            StartDate=payload.get("StartDate"),
            Seats=payload.get("Seats"),
        )
        return state

    elif state.category == Category.CAMPING_RESERVATION:
        place_name = state.canonical_place.get("name") or ""
        payload = {
            "Night": None,
            "PlaceName": place_name,
            "StartDate": None,
        }
        prompt = _prompt_camping(msg, today_iso)
        # ask LLM for StartDate + Night
        result: Dict[str, Any] | None = None
        try:
            result = llm_json(
                prompt=prompt,
                model=settings.llm_model,
                temperature=settings.llm_temperature,
                system="You are a precise extractor that outputs strict JSON.",
            )
        except Exception as exc:
            log_and_trace(state, node, f"llm_error: {exc}", level="WARNING")

        if isinstance(result, dict):
            raw_date = result.get("StartDate")
            if isinstance(raw_date, str) and raw_date.strip():
                payload["StartDate"] = raw_date.strip()
            payload["Night"] = _safe_int(result.get("Night"))

        state.payload = payload

        # compute missing fields and ui requirements
        state.missing_fields = []
        state.ui_requirements = {"need_date": False, "need_seats": False, "need_night": False}

        if not payload.get("StartDate"):
            state.missing_fields.append("StartDate")
            state.ui_requirements["need_date"] = True
        if payload.get("Night") in (None, ""):
            state.missing_fields.append("Night")
            state.ui_requirements["need_night"] = True

        log_and_trace(
            state,
            node,
            "payload_updated",
            PlaceName=payload["PlaceName"],
            StartDate=payload.get("StartDate"),
            Night=payload.get("Night"),
        )
        return state

    else:
        log_and_trace(state, node, "unknown_category", value=str(state.category))
        return state
