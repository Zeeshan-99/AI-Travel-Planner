"""Geocoding fallback via OpenStreetMap Nominatim (used when the LLM
did not supply coordinates)."""
from functools import lru_cache

from geopy.geocoders import Nominatim

_geolocator = Nominatim(user_agent="ai-travel-planner")


@lru_cache(maxsize=256)
def geocode(query: str) -> tuple[float, float] | None:
    try:
        loc = _geolocator.geocode(query, timeout=8)
        if loc:
            return (loc.latitude, loc.longitude)
    except Exception:
        pass
    return None
