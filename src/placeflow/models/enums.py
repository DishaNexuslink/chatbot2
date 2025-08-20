"""Enums for fixed labels used in the graph state."""

from enum import Enum


class Intent(str, Enum):
    """Closed-set intents when no place is found."""
    MEMORY = "memory"
    OTHER = "other"
    CHITCHAT = "chitchat"
    MODIFY = "modify"
    INFORMATION = "information"


class Category(str, Enum):
    """Supported booking categories."""
    HEARST_CASTLE_BOOKING = "Hearst castle booking"
    CAMPING_RESERVATION = "Camping reservation"
