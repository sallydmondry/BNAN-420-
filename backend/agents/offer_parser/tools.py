"""Offer Parser's exclusive geography: which supported metro an office city belongs to.

Resolution order: 1. city nickname (NYC, SF…); 2. a title city of a supported metro; 3. the Census place
crosswalk (each place's nearest supported metro within 60 miles, precomputed at build time).
"""

from __future__ import annotations

from typing import Any, Optional

from backend.core.geo_text import CITY_ALIASES, US_STATES, normalize_state, split_city_state
from backend.core.models import ResolvedLocation
from backend.data.loaders import offer_geography as G

__all__ = [
    "CITY_ALIASES",
    "US_STATES",
    "is_known_place",
    "normalize_state",
    "resolve_city",
    "split_city_state",
    "supported_metros",
]


def _lookup(city: str, state: Optional[str]) -> Optional[tuple[Optional[str], Optional[float], str]]:
    """(nearest supported cbsa or None, distance, state) for a known place, else None."""
    alias = CITY_ALIASES.get(city.lower())
    if alias:
        city, state = alias
    m = G.principal_city_metro(city, state)
    if m is not None:
        return str(m["cbsa"]), 0.0, str(m["state"])
    p = G.place(city, state)
    if p is None:
        return None
    return p["cbsa"], p["distance_mi"], p["state"]


def is_known_place(city_state: str) -> bool:
    """True when the text names a real U.S. place (a supported metro's principal city or a Census place)."""
    city, st = split_city_state(city_state)
    return bool(city) and _lookup(city, st) is not None  # type: ignore[arg-type]


def resolve_city(city: Optional[str], state: Optional[str], basis: str = "office") -> ResolvedLocation:
    """Map an office (or remote home) city to a supported metro (CBSA)."""
    if not city:
        return ResolvedLocation(city=city, state=state, matched=False, method="none", basis="unknown")
    st = normalize_state(state) if state else None
    c = city.strip()
    if not st:
        c2, st2 = split_city_state(c)
        c, st = (c2 or c), st2
    alias = CITY_ALIASES.get(c.lower())
    if alias:
        c, st = alias[0], alias[1]
    b = basis if basis in ("office", "remote_residence") else "office"
    reg = G.metro_registry()
    for _, r in reg.iterrows():
        titles = [t.lower() for t in r["title_cities"].split("|")]
        if c.lower() in titles and (st is None or st in r["states"]):
            return ResolvedLocation(
                city=c,
                state=st or r["state"],
                cbsa=r["cbsa"],
                metro_name=r["short_name"],
                matched=True,
                method="principal_city",
                basis=b,
            )
    hit = _lookup(c, st)
    if hit and hit[0]:
        cbsa, dist, place_state = hit
        r = reg[reg["cbsa"] == cbsa].iloc[0]
        return ResolvedLocation(
            city=c,
            state=st or place_state,
            cbsa=cbsa,
            metro_name=r["short_name"],
            matched=True,
            method=f"nearest_metro ({dist:.0f} mi)",
            basis=b,
        )
    return ResolvedLocation(city=c, state=st, matched=False, method="not_in_dataset", basis=b)


def supported_metros() -> list[dict[str, Any]]:
    """The supported metro areas, for the UI."""
    return [
        {
            "cbsa": r["cbsa"],
            "name": r["short_name"],
            "full_name": r["name"],
            "rank": int(r["rank"]),
            "population": int(r["pop2024"]),
        }
        for _, r in G.metro_registry().sort_values("rank").iterrows()
    ]
