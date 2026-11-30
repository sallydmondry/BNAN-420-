"""Market Agent's exclusive data access: BLS OEWS wages and the SIMULATED review dataset."""

from __future__ import annotations

from backend.data.loaders.reviews import simulated_reviews
from backend.data.loaders.wages import occupation_title, wages_for

__all__ = ["occupation_title", "simulated_reviews", "wages_for"]
