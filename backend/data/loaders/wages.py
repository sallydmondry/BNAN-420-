"""Market Agent's loader: BLS OEWS May 2025 wage percentiles (metro, national fallback)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Optional

import pandas as pd

from backend.core.config import PROCESSED_DIR
from backend.data import catalog


@lru_cache(maxsize=1)
def oews() -> pd.DataFrame:
    """The processed OEWS table (empty if it was never built)."""
    p = PROCESSED_DIR / "oews.parquet"
    return pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=["soc", "area", "occ_title", "p50"])


def occupation_title(soc_code: str) -> Optional[str]:
    """BLS occupation title for a SOC code, or None when OEWS has no such occupation."""
    df = oews()
    hit = df[df["soc"] == soc_code]
    return None if hit.empty else str(hit.iloc[0]["occ_title"])


def wages_for(soc_code: str, cbsa: Optional[str]) -> Optional[dict[str, Any]]:
    """OEWS annual wage percentiles for an occupation in a metro, falling back to national."""
    df = oews()
    if df.empty:
        return None
    rows = df[df["soc"] == soc_code]
    for area, level in ((cbsa, "metro"), ("99999", "national")):
        if area is None:
            continue
        r = rows[rows["area"] == area]
        if not r.empty and not pd.isna(r.iloc[0]["p50"]):
            x = r.iloc[0]
            out: dict[str, Any] = {
                k: (None if pd.isna(x[k]) else float(x[k]))
                for k in ("p10", "p25", "p50", "p75", "p90", "mean", "employment")
            }
            out |= {
                "area_name": x["area_title"],
                "area_level": level,
                "occ_title": x["occ_title"],
                "p90_topcoded": bool(x.get("p90_flag", False)),
                "source": catalog.source_ref("oews"),
            }
            return out
    return None
