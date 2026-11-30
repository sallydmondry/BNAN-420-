"""Offer Parser's loader: the supported-metro registry and the Census place → metro crosswalk (no coordinates)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Optional

import pandas as pd

from backend.core.config import PROCESSED_DIR


@lru_cache(maxsize=1)
def metro_registry() -> pd.DataFrame:
    """The 52 supported metros: CBSA, names, principal/title cities, states, population rank."""
    return pd.read_parquet(PROCESSED_DIR / "metro_registry.parquet")


@lru_cache(maxsize=1)
def _crosswalk() -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED_DIR / "place_metro.parquet")
    df["name_lower"] = df["name"].str.lower()
    return df


def principal_city_metro(city: str, state: Optional[str]) -> Optional[dict[str, Any]]:
    """The largest supported metro whose principal city is ``city`` (and in ``state`` if given)."""
    m = metro_registry()
    hit = m[(m["principal_city"].str.lower() == city.lower()) & ((m["state"] == state) if state else True)]
    if hit.empty:
        return None
    return dict(hit.sort_values("pop2024", ascending=False).iloc[0])


def place(city: str, state: Optional[str]) -> Optional[dict[str, Any]]:
    """First Census place named ``city`` (in ``state`` if given) with its nearest supported metro, if any."""
    xw = _crosswalk()
    q = xw[xw["name_lower"] == city.lower().replace("saint ", "st. ")]
    if state:
        q = q[q["state"] == state]
    if q.empty:
        return None
    r = q.iloc[0]
    cbsa = r["cbsa"] if isinstance(r["cbsa"], str) else None
    return {
        "name": r["name"],
        "state": r["state"],
        "cbsa": cbsa,
        "distance_mi": None if cbsa is None else float(r["distance_mi"]),
    }
