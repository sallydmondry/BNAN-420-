"""Offer Parser input view. It is the only agent that ever sees raw offer content."""

from __future__ import annotations

from typing import Optional

from backend.core.agent_base import ReadOnlyView
from backend.core.models import RawOffer


class ParserProfile(ReadOnlyView):
    """The one profile field the parser needs: where the user would live if an offer is fully remote."""

    remote_city: Optional[str] = None


class OfferParserView(ReadOnlyView):
    """One raw offer (the orchestrator runs one parser per offer) plus the remote-city hint."""

    raw_offers: dict[str, RawOffer]
    user_profile: ParserProfile
