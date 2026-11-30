"""Split the processed public data into one set of tables per agent (build time, no network).

``download_data.py`` builds the shared intermediates (Census places, the metro list, ACS + ZORI). This step
derives the files each agent alone loads at runtime, so no runtime file is read by two agents:

* Offer Parser        ``metro_registry.parquet``  metro names / title cities / states (no coordinates)
                      ``place_metro.parquet``     every Census place → nearest supported metro within 60 mi
* Cost of Living      ``rents.parquet``           ACS median gross rent by bedrooms + Zillow ZORI
* Lifestyle           ``lifestyle_metros.parquet`` coordinates, population, age 22–34 share, commute
                      ``place_coords.parquet``    Census place coordinates (distance to the user's home city)

    .venv/bin/python -m backend.data.build_agent_tables      # re-split from the intermediates
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.core.config import PROCESSED_DIR

NEAREST_METRO_MAX_MI = 60.0
RENT_COLS = [
    "cbsa",
    "acs_rent_all",
    "acs_rent_0br",
    "acs_rent_1br",
    "acs_rent_2br",
    "acs_rent_3br",
    "acs_rent_4br",
    "zori_region",
    "zori_latest",
    "zori_latest_month",
    "zori_yoy_pct",
    "zori_2024_avg",
]
LIFESTYLE_COLS = [
    "cbsa",
    "short_name",
    "principal_city",
    "state",
    "pop2024",
    "lat",
    "lon",
    "population_acs",
    "share_22_34",
    "mean_commute_min",
]


def _haversine(lat1: Any, lon1: Any, lat2: float, lon2: float) -> Any:
    """Great-circle miles (vectorized over the first point)."""
    r = 3958.8
    p1, p2 = np.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * math.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def place_metro_crosswalk(places: pd.DataFrame, metros: pd.DataFrame) -> pd.DataFrame:
    """Each place's nearest supported metro (distance to the principal city or the metro centroid, ≤ 60 mi)."""
    best_d = np.full(len(places), np.inf)
    best_c = np.array([None] * len(places), dtype=object)
    for _, m in metros.iterrows():
        d = np.minimum(
            _haversine(places["lat"].to_numpy(), places["lon"].to_numpy(), m["lat"], m["lon"]),
            _haversine(places["lat"].to_numpy(), places["lon"].to_numpy(), m["cbsa_lat"], m["cbsa_lon"]),
        )
        better = d < best_d
        best_d[better], best_c[better] = d[better], m["cbsa"]
    within = best_d <= NEAREST_METRO_MAX_MI
    return pd.DataFrame(
        {
            "name": places["name"],
            "state": places["state"],
            "cbsa": np.where(within, best_c, None),
            "distance_mi": np.where(within, best_d, np.nan),
        }
    )


def split(
    places: pd.DataFrame, metros: pd.DataFrame, metro_stats: pd.DataFrame, out_dir: Path = PROCESSED_DIR
) -> dict[str, dict[str, Any]]:
    """Write the per-agent tables; returns manifest entries for them."""
    reg = metros[["cbsa", "name", "short_name", "principal_city", "state", "states", "title_cities", "pop2024", "rank"]]
    xw = place_metro_crosswalk(places, metros)
    rents = metro_stats[RENT_COLS]
    life = metros.merge(metro_stats, on="cbsa", how="left")[LIFESTYLE_COLS]
    coords = places[["name", "state", "lat", "lon"]]
    tables = {
        "metro_registry": reg,
        "place_metro": xw,
        "rents": rents,
        "lifestyle_metros": life,
        "place_coords": coords,
    }
    for name, df in tables.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)
    gaz = {
        "url": "https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html",
        "data_year": "2024",
        "real": True,
    }
    return {
        "metro_registry": {
            "rows": len(reg),
            "agent": "offer_parser",
            "data_year": "2024",
            "real": True,
            "source": "Census Bureau Vintage 2024 CBSA population estimates (52 largest metros)",
        },
        "place_metro": {
            "rows": len(xw),
            "agent": "offer_parser",
            **gaz,
            "source": "Derived from the Census 2024 Gazetteer: each place's supported metro within "
            f"{NEAREST_METRO_MAX_MI:.0f} miles (no coordinates)",
        },
        "rents": {
            "rows": len(rents),
            "agent": "cost_of_living",
            "real": True,
            "source": "Census ACS 2024 1-year (B25031, B25064) + Zillow ZORI",
            "url": "https://www.census.gov/programs-surveys/acs",
            "zori_url": "https://files.zillowstatic.com/research/public_csvs/zori/"
            "Metro_zori_uc_sfrcondomfr_sm_month.csv",
            "data_year": f"ACS 2024; ZORI {rents['zori_latest_month'].iloc[0]}",
        },
        "lifestyle_metros": {
            "rows": len(life),
            "agent": "lifestyle",
            "real": True,
            "data_year": "2024",
            "source": "Census ACS 2024 1-year (B01001, B08013, B08303), Vintage 2024 population, "
            "2024 Gazetteer coordinates",
            "url": "https://www.census.gov/programs-surveys/acs",
        },
        "place_coords": {
            "rows": len(coords),
            "agent": "lifestyle",
            **gaz,
            "source": "U.S. Census Bureau 2024 Gazetteer (place coordinates)",
        },
    }


def main() -> None:
    """Re-split from the committed intermediates and update the manifest."""
    build = PROCESSED_DIR / "_build"
    places = pd.read_parquet(build / "places.parquet")
    metros = pd.read_parquet(build / "metros.parquet")
    stats = pd.read_parquet(build / "metro_stats.parquet")
    entries = split(places, metros, stats)
    mpath = PROCESSED_DIR / "manifest.json"
    manifest = json.loads(mpath.read_text())
    manifest["tables"].update(entries)
    mpath.write_text(json.dumps(manifest, indent=1))
    for k, v in entries.items():
        print(f"  ✓ {k}.parquet ({v['rows']} rows) → {v['agent']}")


if __name__ == "__main__":
    main()
