"""Data catalog: provenance of every processed dataset (``manifest.json``). Metadata only, no domain data.

This is the one data module shared across the app (the API's /api/sources and each loader's citations). It never
returns rent, wages, taxes or any other number an agent computes with.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Optional

from backend.core.config import PROCESSED_DIR
from backend.core.models import SourceRef


@lru_cache(maxsize=1)
def manifest() -> dict[str, Any]:
    """Data provenance written by download_data.py."""
    p = PROCESSED_DIR / "manifest.json"
    return json.loads(p.read_text()) if p.exists() else {}


def table_meta(table: str) -> dict[str, Any]:
    """Manifest entry for one processed table (source, year, url, real/simulated)."""
    return dict(manifest().get("tables", {}).get(table, {}))


def source_ref(table: str, name: Optional[str] = None) -> SourceRef:
    """Citation for a processed table."""
    meta = table_meta(table)
    return SourceRef(
        name=name or meta.get("source", table),
        data_year=str(meta.get("data_year", "")),
        url=meta.get("url"),
        real=bool(meta.get("real", True)),
    )


def table_available(table: str) -> bool:
    """True when the processed table file exists."""
    return (PROCESSED_DIR / f"{table}.parquet").exists() or (PROCESSED_DIR / f"{table}.json").exists()
