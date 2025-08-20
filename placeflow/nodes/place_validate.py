"""Validate extracted place text against an in-memory places list (strings or dicts).

Reads:
    state.extracted_place_text

Writes:
    state.place_found : bool
    state.canonical_place : dict | None   # {"id": "...", "name": "...", "aliases": [...]}
    state.conf["place_match"] : float     # 0.0–1.0 similarity score
"""

from __future__ import annotations

import re
from typing import List, Dict, Optional, Tuple, Iterable, Any

from placeflow.models.state import State
from placeflow.config.settings import get_settings
from placeflow.utils.fuzzy import norm_text, similarity
from placeflow.utils.logger import log_and_trace, get_logger
# from placeflow.data.places_list import PLACES as RAW_PLACES  # may contain strings or dicts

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


def _norm_variants(text: str) -> Set[str]:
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

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Normalizing PLACES (strings → dicts)
# ---------------------------------------------------------------------------

_PLACES_NORM: List[Dict[str, Any]] = []
_NORMALIZED = False


from typing import List, Dict, Union, Any

PlaceItem = Union[str, Dict[str, Any]]
RAW_PLACES: List[PlaceItem] = [
    "angel island",
    "Lake Perris SRA",
    "Anza-Borrego Desert SP",
    "Big Basin Redwoods SP",
    "Calaveras Big Trees SP",
    "Carpinteria SB",
    "Cuyamaca Rancho SP",
    "El Capitan SB",
    "Angel Island SP",
    "Año Nuevo SP",
    "Auburn SRA",
    "Benbow SRA",
    "Big Basin Redwoods  SP Tent Cabins",
    "Bolsa Chica SB",
    "Bothe-Napa Valley SP",
    "Brannan Island SRA",
    "Butano SP",
    "California State Railroad Museum",
    "Castle Crags SP",
    "Caswell Memorial SP",
    "China Camp SP",
    "Chino Hills SP",
    "Clear Lake SP",
    "Clear Lake SP Cabins",
    "Colonel Allensworth SHP",
    "Columbia SHP Hotels and Cottages",
    "Colusa-Sacramento River SRA",
    "Cosmopolitan Hotel",
    "Crystal Cove SP Beach Cottages",
    "Crystal Cove SP Moro Campground",
    "D.L. Bliss SP",
    "Del Norte Coast Redwood SP Mill Creek Campground",
    "Doheny SB",
    "Donner Memorial SP",
    "Emerald Bay SP",
    "Emma Wood SB",
    "Folsom Lake SRA",
    "Fort Tejon SHP",
    "Fremont Peak SP",
    "Gaviota SP",
    "Sonoma SHP General Vallejo's Home",
    "George J. Hatfield SRA",
    "Governor's Mansion SHP",
    "Grizzly Creek Redwoods SP",
    "Grover Hot Springs SP",
    "Half Moon Bay SB",
    "Hendy Woods SP",
    "Henry Cowell Redwoods SP",
    "Henry W Coe SP",
    "Humboldt Redwoods SP",
    "Huntington SB",
    "Indian Grinding Rock SHP",
    "Jedediah Smith Redwoods SP",
    "Julia Pfeiffer Burns SP",
    "Lake Oroville SRA",
    "Lake Perris SRA",
    "Leland Stanford Mansion SHP",
    "Leo Carrillo SP",
    "Limekiln SP",
    "Little Basin State Park",
    "Mackerricher SP",
    "Malakoff Diggins SHP",
    "Malibu Creek SP",
    "Manchester SP",
    "Manresa SB",
    "Marshall Gold Discovery SHP",
    "Mcarthur-Burney Falls Memorial SP",
    "Mcarthur-Burney Falls Mem SP Cabins",
    "Mcconnell SRA",
    "Mcgrath SB",
    "Millerton Lake SRA",
    "Montana De Oro SP",
    "Morro Bay SP",
    "Morro Strand SB",
    "Mount Tamalpais SP",
    "Mount Diablo SP",
    "Mt. San Jacinto SP",
    "New Brighton SB",
    "Oceano Dunes SVRA",
    "Palomar Mountain SP",
    "Sue-meg SP",
    "Petaluma Adobe SHP",
    "Pfeiffer Big Sur SP",
    "Pismo SB",
    "Plumas-Eureka SP",
    "Point Lobos SNR",
    "Point Mugu SP",
    "Portola Redwoods SP",
    "Prairie Creek Redwoods SP Elk Prairie Campground",
    "Prairie Creek Redwoods SP Gold Bluffs Beach Camp",
    "Railtown 1897 SHP",
    "Refugio SB",
    "Richardson Grove SP",
    "Russian Gulch SP",
    "Saddleback Butte SP",
    "Salt Point SP",
    "Salton Sea SRA",
    "Samuel P. Taylor SP",
    "Samuel P. Taylor SP Cabins",
    "San Clemente SB",
    "San Clemente SB (The Holidays Vintage Trailers)",
    "San Elijo SB",
    "San Juan Bautista SHP",
    "San Luis Reservoir SRA",
    "San Onofre SB",
    "Hearst San Simeon SP",
    "Seacliff SB",
    "Silver Strand SB",
    "Silverwood Lake SRA",
    "Sonoma SHP Barracks",
    "Sonoma Coast State Park",
    "Sonoma SHP Mission",
    "South Carlsbad SB",
    "Standish-Hickey SRA",
    "California State Capitol Museum",
    "State Indian Museum (SHP)",
    "Sugar Pine Point SP",
    "Sugarloaf Ridge SP",
    "Sunset SB",
    "Sutters Fort SHP",
    "Tahoe SRA",
    "The California Museum",
    "Turlock Lake SRA",
    "Van Damme SP",
    "Woodson Bridge SRA",
    "Admiral William Standley SRA",
    "Ahjumawi Lava Springs SP",
    "Albany",
    "Anderson Marsh SHP",
    "Andrew Molera SP",
    "Trione-Annadel SP",
    "Antelope Valley California Poppy Reserve (SNR)",
    "Antelope Valley Indian Museum SHP",
    "Armstrong Redwoods SNR",
    "Arthur B. Ripley Desert Woodland SP",
    "Asilomar SB",
    "Austin Creek SRA",
    "Azalea SNR",
    "Bale Grist Mill SHP",
    "Bean Hollow SB",
    "Benicia Capitol SHP",
    "Benicia SRA",
    "Bethany Reservoir SRA",
    "Bidwell Mansion SHP",
    "Bidwell-Sacramento River SP",
    "Bodie SHP",
    "Border Field SP",
    "Burleigh H. Murray Ranch",
    "Burton Creek SP",
    "Butte City Project",
    "Ca State Mining & Mineral Museum",
    "California Citrus SHP",
    "California Indian Heritage Center SP",
    "Cambria State Marine Park",
    "Candlestick Point SRA",
    "Cardiff SB",
    "Carlsbad SB",
    "Carmel River SB",
    "Carnegie SVRA",
    "Caspar Headlands SB",
    "Caspar Headlands Snr",
    "Castaic Lake SRA",
    "Castle Rock SP",
    "Cayucos SB",
    "Chumash Painted Cave SHP",
    "Clay Pit SVRA",
    "Corona Del Mar SB",
    "Delta Meadows",
    "Dockweiler SB",
    "El Presidio De Santa Barbara SHP",
    "Emeryville Crescent",
    "Empire Mine SHP",
    "Estero Bluffs SP",
    "Folsom Powerhouse SHP",
    "Fort Humboldt SHP",
    "Fort Ord Dunes SP",
    "Fort Ross SHP",
    "Franks Tract SRA",
    "Garrapata SP",
    "Gray Whale Cove SB",
    "Great Valley Grasslands SP",
    "Greenwood SB",
    "Harmony Headlands State Park",
    "Harry A. Merlo SRA",
    "Hatton Canyon",
    "Heber Dunes SVRA",
    "Hollister Hills SVRA",
    "Humboldt Lagoons SP",
    "Hungry Valley SVRA",
    "Indio Hills Palms",
    "Jack London SHP",
    "John B. Dewitt Redwoods SNR",
    "John Little SNR",
    "Jug Handle SNR",
    "Kenneth Hahn SRA",
    "Kings Beach SRA",
    "Kruse Rhododendron SNR",
    "La Purísima Mission SHP",
    "Lake Del Valle SRA",
    "Lake Valley SRA",
    "Leucadia SB",
    "Lighthouse Field SB",
    "Little River SB",
    "Los Angeles State Historic Park",
    "Los Encinos SHP",
    "Los Osos Oaks SNR",
    "Mailliard Redwoods SNR",
    "Malibu Lagoon SB",
    "Mandalay SB",
    "Marconi Conference Center SHP",
    "Marina SB",
    "Marsh Creek State Park",
    "Martial Cottle Park",
    "Mclaughlin Eastshore State Park (State Seashore)",
    "Mendocino Headlands SP",
    "Mendocino Woodlands SP",
    "Mono Lake Tufa SNR",
    "Montara SB",
    "Monterey SB",
    "Monterey SHP",
    "Montgomery Woods SNR",
    "Moonlight SB",
    "Moss Landing SB",
    "Natural Bridges SB",
    "Navarro River Redwoods SP",
    "Ocotillo Wells SVRA",
    "Olompali SHP",
    "Pacheco SP",
    "Pacifica SB",
    "Pelican SB",
    "Pescadero SB",
    "Picacho SRA",
    "Pigeon Point Light Station SHP",
    "Pío Pico SHP",
    "Placerita Canyon SP",
    "Point Cabrillo Light Station SHP",
    "Point Dume SB",
    "Point Lobos Ranch",
    "Point Sal SB",
    "Point Sur SHP",
    "Pomponio SB",
    "Prairie City SVRA",
    "Providence Mountains SRA",
    "Rancho San Andrès Castro Adobe",
    "Red Rock Canyon SP",
    "Reynolds Wc",
    "Rio De Los Angeles State Park",
    "Robert H. Meyer Memorial SB",
    "Robert Louis Stevenson SP",
    "Robert W. Crown Memorial SB",
    "Salinas River SB",
    "San Bruno Mountain SP",
    "San Buenaventura SB",
    "San Gregorio SB",
    "San Pasqual Battlefield SHP",
    "San Timoteo Canyon",
    "Santa Cruz Mission SHP",
    "Santa Monica SB",
    "Santa Susana Pass SHP",
    "Schooner Gulch SB",
    "Shasta SHP",
    "Sinkyone Wilderness SP",
    "Smithe Redwoods SNR",
    "South Yuba River SP",
    "Stone Lake",
    "Sutter Buttes SP",
    "The Forest Of Nisene Marks SP",
    "Thornton SB",
    "Tolowa Dunes SP",
    "Tomales Bay SP",
    "Tomo-Kahni SHP",
    "Topanga SP",
    "Torrey Pines SB",
    "Torrey Pines SNR",
    "Trinidad SB",
    "Tule Elk SNR",
    "Twin Lakes SB",
    "Verdugo Mountains",
    "Ward Creek",
    "Washoe Meadows SP",
    "Wassama Round House SHP",
    "Watts Towers Of Simon Rodia SHP",
    "Weaverville Joss House SHP",
    "Westport-Union Landing SB",
    "Wilder Ranch SP",
    "Wildwood Canyon",
    "Will Rogers SB",
    "Will Rogers SHP",
    "William B. Ide Adobe SHP",
    "Woodland Opera House SHP",
    "Zmudowski SB",
    "RecDynamics",
    "Crystal Cove SP",
    "Enderts Beach",
    "Old Sacramento SHP",
    "Baldwin Hills Scenic Overlook",
    "Gold Bluffs Beach SP",
    "Big basin red wood",
    "Mountain Vally",
    "private tour",
    "Evening Tour",
    "grand room",
    "Grand Rooms Accessible (ADA)",
    "Upstairs Suites",
    "Cottages & Kitchen",
    "Designing the Dream",
    "Art of San Simeon",
    "Hearst and Hollywood",
    "Evening Tour Accessible (ADA)",
    "Holiday Twilight",
    "Holiday Twilight Accessible (ADA)",
    "School Tour",
    "Julia Morgan Tour",
    "Arrow Rock State Historic Site"

]


def _slugify(text: str) -> str:
    t = (text or "").lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    t = "_".join(t.split())
    return t


def _normalize_item(item: Any) -> Optional[Dict[str, Any]]:
    if item is None:
        return None
    if isinstance(item, str):
        name = item.strip()
        if not name:
            return None
        return {"id": _slugify(name), "name": name, "aliases": []}
    if isinstance(item, dict):
        name = (item.get("name") or "").strip()
        if not name:
            return None
        pid = (item.get("id") or "").strip() or _slugify(name)
        aliases = item.get("aliases") or []
        clean_aliases: List[str] = []
        for a in aliases:
            try:
                s = str(a).strip()
                if s:
                    clean_aliases.append(s)
            except Exception:
                continue
        return {"id": pid, "name": name, "aliases": clean_aliases}
    return None


def _get_places() -> List[Dict[str, Any]]:
    global _PLACES_NORM, _NORMALIZED
    if _NORMALIZED and _PLACES_NORM:
        return _PLACES_NORM

    out: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for item in (RAW_PLACES or []):
        p = _normalize_item(item)
        if not p:
            continue
        key = norm_text(p.get("name", "")) or p.get("id", "")
        if key and key not in seen:
            out.append(p)
            seen.add(key)

    _PLACES_NORM = out
    _NORMALIZED = True
    return _PLACES_NORM


# ---------------------------------------------------------------------------
# Matching helpers
# ---------------------------------------------------------------------------

def _texts_for_place(place: Dict) -> List[str]:
    """All normalized variants for a place (id, name, aliases; with abbrev variants if available)."""
    parts: List[str] = []
    for raw in [place.get("id", ""), place.get("name", "")]:
        if raw:
            parts.extend(_norm_variants(raw))
    for alias in (place.get("aliases") or []):
        parts.extend(_norm_variants(alias))

    seen = set()
    uniq: List[str] = []
    for t in parts:
        key = norm_text(t)
        if key and key not in seen:
            uniq.append(key)
            seen.add(key)
    return uniq


def _query_variants(text: str) -> List[str]:
    if not text:
        return []
    variants = _norm_variants(text)
    orig = norm_text(text)
    others = [v for v in sorted(variants) if v != orig]
    return [orig] + others


def _exact_match(q_variants: Iterable[str], places: List[Dict]) -> Optional[Dict]:
    for p in places:
        cand_set = set(_texts_for_place(p))
        for q in q_variants:
            if q in cand_set:
                return p
    return None


def _best_fuzzy_match(
    q_variants: Iterable[str],
    places: List[Dict],
    threshold: float,
) -> Optional[Tuple[Dict, float]]:
    best_place: Optional[Dict] = None
    best_score: float = 0.0

    for p in places:
        cand_texts = _texts_for_place(p)
        score = 0.0
        for q in q_variants:
            for c in cand_texts:
                s = similarity(q, c)
                if s > score:
                    score = s
        if score > best_score:
            best_score = score
            best_place = p

    if best_place and best_score >= threshold:
        return best_place, best_score
    return None


# ---------------------------------------------------------------------------
# Node entrypoint
# ---------------------------------------------------------------------------

def place_validate(state: State) -> State:
    node = "place_validate"
    settings = get_settings()

    extracted = (state.extracted_place_text or "").strip()
    if not extracted:
        state.place_found = False
        state.canonical_place = None
        state.conf["place_match"] = 0.0
        log_and_trace(state, node, "no_extracted_text")
        return state

    places = _get_places()
    if not places:
        state.place_found = False
        state.canonical_place = None
        state.conf["place_match"] = 0.0
        log_and_trace(state, node, "empty_places_list")
        return state

    q_variants = _query_variants(extracted)

    exact = _exact_match(q_variants, places)
    if exact:
        state.place_found = True
        state.canonical_place = exact
        state.conf["place_match"] = 1.0
        log_and_trace(state, node, "exact_match", value=exact.get("name", ""))
        return state

    fuzzy = _best_fuzzy_match(q_variants, places, settings.place_match_threshold)
    if fuzzy:
        place, score = fuzzy
        state.place_found = True
        state.canonical_place = place
        state.conf["place_match"] = float(score)
        log_and_trace(
            state,
            node,
            "fuzzy_match",
            value=place.get("name", ""),
            score=round(float(score), 3),
        )
        return state

    state.place_found = False
    state.canonical_place = None
    state.conf["place_match"] = 0.0
    log_and_trace(state, node, "no_match", query=extracted)
    return state
