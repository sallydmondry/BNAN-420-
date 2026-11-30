"""Market Agent input view: title, company, base pay and metro for each offer, plus any reviews the user pasted."""

from __future__ import annotations

from typing import Optional

from pydantic import Field

from backend.core.agent_base import ReadOnlyView
from backend.core.models import Extracted


class MarketFields(ReadOnlyView):
    """The three offer terms the benchmark needs."""

    company: Extracted[str]
    job_title: Extracted[str]
    base_salary: Extracted[float]


class MarketLocation(ReadOnlyView):
    """The matched metro (OEWS wages are published per metro)."""

    cbsa: Optional[str] = None
    metro_name: Optional[str] = None


class MarketOffer(ReadOnlyView):
    """One offer as the Market Agent sees it."""

    fields: MarketFields
    location: MarketLocation


class MarketView(ReadOnlyView):
    """Everything the Market Agent may read."""

    parsed_offers: dict[str, MarketOffer]
    pasted_reviews: dict[str, str] = Field(default_factory=dict, repr=False)
