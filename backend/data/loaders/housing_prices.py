"""Cost of Living Agent's loader: rents (ACS × ZORI), BEA Regional Price Parities, BLS Consumer Expenditure."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache, lru_cache
from typing import Any, Optional

import pandas as pd

from backend.core.config import PROCESSED_DIR
from backend.core.models import SourceRef
from backend.data import catalog


@dataclass
class RentEstimate:
    """Market rent for a whole unit of a given size in one metro."""

    cbsa: str
    bedrooms: int
    unit_rent: float  # whole unit, per month
    acs_bedroom_median: float
    acs_all_median: float
    zori_latest: float
    zori_month: str
    zori_yoy_pct: float
    formula: str
    sources: list[SourceRef]


@cache
def _table(name: str) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / f"{name}.parquet")


def _row(table: str, cbsa: str) -> Optional[pd.Series]:
    df = _table(table)
    r = df[df["cbsa"] == cbsa]
    return None if r.empty else r.iloc[0]


@lru_cache(maxsize=1)
def consumer_expenditure() -> dict[str, Any]:
    """BLS CE national mean annual spending by category (one-person household)."""
    return json.loads((PROCESSED_DIR / "consumer_expenditure.json").read_text())


def rent_for(cbsa: str, bedrooms: int) -> Optional[RentEstimate]:
    """Current market rent for a whole unit with ``bedrooms`` bedrooms.

    rent = Zillow ZORI (latest month, typical asking rent) × ACS median gross rent for that bedroom count
    ÷ ACS median gross rent for all units. ZORI sets today's market level; ACS supplies the bedroom mix.
    """
    s = _row("rents", cbsa)
    if s is None:
        return None
    b = int(min(max(bedrooms, 0), 4))
    acs_b, acs_all, z = s.get(f"acs_rent_{b}br"), s.get("acs_rent_all"), s.get("zori_latest")
    if pd.isna(acs_b) or pd.isna(acs_all) or pd.isna(z) or not acs_all:
        return None
    unit = float(z) * float(acs_b) / float(acs_all)
    label = "studio" if b == 0 else f"{b}-bedroom"
    formula = (
        f"Zillow ZORI ${z:,.0f} ({s['zori_latest_month']}) × ACS {label} median ${acs_b:,.0f} "
        f"÷ ACS all-units median ${acs_all:,.0f} = ${unit:,.0f}/mo for the whole unit"
    )
    sources = [
        SourceRef(
            name="Zillow Observed Rent Index (ZORI), all homes, smoothed",
            data_year=str(s["zori_latest_month"]),
            url=catalog.table_meta("rents").get("zori_url"),
        ),
        SourceRef(
            name="Census ACS 2024 1-year B25031 / B25064 median gross rent",
            data_year="2024",
            url="https://www.census.gov/programs-surveys/acs",
        ),
    ]
    return RentEstimate(
        cbsa=cbsa,
        bedrooms=b,
        unit_rent=unit,
        acs_bedroom_median=float(acs_b),
        acs_all_median=float(acs_all),
        zori_latest=float(z),
        zori_month=str(s["zori_latest_month"]),
        zori_yoy_pct=float(s["zori_yoy_pct"]),
        formula=formula,
        sources=sources,
    )


def rpp_for(cbsa: str) -> Optional[dict[str, Any]]:
    """BEA Regional Price Parities (U.S. = 100)."""
    r = _row("rpp", cbsa)
    if r is None or pd.isna(r.get("rpp_all")):
        return None
    return {k: float(r[k]) for k in ("rpp_all", "rpp_goods", "rpp_housing", "rpp_utilities", "rpp_other")} | {
        "year": int(r["rpp_year"]),
        "source": catalog.source_ref("rpp"),
    }
