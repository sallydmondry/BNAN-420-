"""Lifestyle Agent's loader: metro coordinates/demographics/commute, NOAA climate, parks nearby, place coordinates."""

from __future__ import annotations

import math
from functools import cache
from typing import Any, Optional

import pandas as pd

from backend.core.config import PROCESSED_DIR


@cache
def _table(name: str) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / f"{name}.parquet")


def metro_facts() -> pd.DataFrame:
    """One row per supported metro: coordinates, population, age mix, commute, climate and nearby parks."""
    df = _table("lifestyle_metros")
    for t in ("climate", "outdoors"):
        df = df.merge(_table(t), on="cbsa", how="left")
    return df


def principal_city_point(city: str, state: Optional[str]) -> Optional[tuple[float, float, str]]:
    """Coordinates of a supported metro's principal city (largest metro first)."""
    m = _table("lifestyle_metros")
    hit = m[(m["principal_city"].str.lower() == city.lower()) & ((m["state"] == state) if state else True)]
    if hit.empty:
        return None
    r = hit.sort_values("pop2024", ascending=False).iloc[0]
    return float(r["lat"]), float(r["lon"]), f"{r['principal_city']}, {r['state']}"


def place_point(city: str, state: Optional[str]) -> Optional[tuple[float, float, str]]:
    """Coordinates of the first Census place named ``city`` (in ``state`` if given)."""
    places = _table("place_coords")
    q = places[places["name"].str.lower() == city.lower().replace("saint ", "st. ")]
    if state:
        q = q[q["state"] == state]
    if q.empty:
        return None
    r = q.iloc[0]
    return float(r["lat"]), float(r["lon"]), f"{r['name']}, {r['state']}"


def haversine_mi(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles."""
    r = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def row(cbsa: str) -> Optional[dict[str, Any]]:
    """Lifestyle facts for one metro, NaN as None."""
    df = metro_facts()
    hit = df[df["cbsa"] == cbsa]
    if hit.empty:
        return None
    return {str(k): (None if isinstance(v, float) and math.isnan(v) else v) for k, v in hit.iloc[0].to_dict().items()}
