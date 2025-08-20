"""Shared graph state model with simple, consistent field names."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from .enums import Intent, Category


class State(BaseModel):
    # Raw input
    message_text: str = ""

    # Place extraction + validation
    extracted_place_text: Optional[str] = None
    place_found: Optional[bool] = None
    canonical_place: Optional[Dict[str, Any]] = None  # {"id": "...", "name": "..."}

    # Intents (used only when place_found == False)
    primary_intent: Optional[Intent] = None
    secondary_intent: Optional[Intent] = None

    # Category (set after place is found)
    category: Optional[Category] = None

    # Booking payload (varies by category)
    payload: Dict[str, Any] = Field(default_factory=dict)

    # What is missing for UI to ask next
    missing_fields: List[str] = Field(default_factory=list)
    ui_requirements: Dict[str, bool] = Field(default_factory=dict)

    # Confidence scores and diagnostics
    conf: Dict[str, float] = Field(default_factory=dict)
    trace: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)

    def add_trace(self, node: str, event: str) -> None:
        """Append a human-readable step to the trace."""
        self.trace.append(f"{node}: {event}")

    def require(self, *fields: str) -> None:
        """Mark fields as missing if they are not present or empty in payload."""
        for name in fields:
            value = self.payload.get(name)
            if value is None or (isinstance(value, string_types()) and not value.strip()):
                if name not in self.missing_fields:
                    self.missing_fields.append(name)

    def to_dict(self) -> Dict[str, Any]:
        """Return a plain dict for logging or UI."""
        return self.model_dump()


def string_types():
    """Small helper to avoid isinstance(..., str) in older py configs."""
    return (str,)
