"""Simple runtime settings loaded from environment variables (no backend URL yet)."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    # LLM
    llm_model: str
    llm_temperature: float

    # Fuzzy matching
    place_match_threshold: float  # 0.0–1.0 similarity cutoff
    fuzzy_min_length: int         # skip fuzzy if text shorter than this

    # Data paths
    places_csv_path: str

    # Logging
    log_level: str


def _default_places_csv() -> str:
    # default to package data/places.csv
    return str((Path(__file__).resolve().parents[1] / "data" / "places.csv"))


def get_settings() -> Settings:
    """Create a Settings object from environment variables (with safe defaults)."""
    return Settings(
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
        place_match_threshold=float(os.getenv("PLACE_MATCH_THRESHOLD", "0.9")),
        fuzzy_min_length=int(os.getenv("FUZZY_MIN_LENGTH", "3")),
        places_csv_path=os.getenv("PLACES_CSV_PATH", _default_places_csv()),
        log_level=os.getenv("PLACEFLOW_LOG_LEVEL", "INFO"),
    )
