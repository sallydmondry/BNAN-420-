"""Lifestyle Agent's exclusive data access: climate, parks, age mix, commute and coordinates. No money data."""

from __future__ import annotations

from typing import Any, Optional

from backend.core.geo_text import CITY_ALIASES, split_city_state
from backend.data.loaders import lifestyle as D


def metro_ids() -> list[str]:
    """CBSA codes of every supported metro (the ranking universe)."""
    return list(D.metro_facts()["cbsa"])


def metro_profile(cbsa: str) -> Optional[dict[str, Any]]:
    """Lifestyle facts for one metro (climate, parks, age mix, commute, population, coordinates)."""
    return D.row(cbsa)


def geocode(city_state: str) -> Optional[tuple[float, float, str]]:
    """(lat, lon, 'City, ST') for the user's home city: a supported metro's principal city, else any Census place."""
    city, st = split_city_state(city_state)
    if not city:
        return None
    alias = CITY_ALIASES.get(city.lower())
    if alias:
        city, st = alias
    return D.principal_city_point(city, st) or D.place_point(city, st)


def miles_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles."""
    return D.haversine_mi(lat1, lon1, lat2, lon2)
