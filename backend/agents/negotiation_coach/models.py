"""Negotiation Coach input view: the finished decision, the market benchmarks, and each offer's stated terms."""

from __future__ import annotations

from typing import Optional

from backend.core.agent_base import ReadOnlyView
from backend.core.models import Decision, MarketReport, OfferFields


class CoachOffer(ReadOnlyView):
    """One offer's label and stated terms (what the letter said, and didn't)."""

    label: str = ""
    fields: OfferFields


class NegotiationView(ReadOnlyView):
    """Everything the Negotiation Coach may read."""

    decision: Optional[Decision] = None
    market_benchmarks: Optional[MarketReport] = None
    parsed_offers: dict[str, CoachOffer]
