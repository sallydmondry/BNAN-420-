"""Decision Strategist input view: every other agent's output, the offers' identity, and the user's weights.

It sees no raw data and no offer terms beyond the labels it needs to name each offer.
"""

from __future__ import annotations

from typing import Optional

from pydantic import Field

from backend.core.agent_base import ReadOnlyView
from backend.core.models import (
    CityBudgetReport,
    DecisionWeights,
    Extracted,
    LifestyleReport,
    MarketReport,
    PaycheckReport,
)


class StrategistFields(ReadOnlyView):
    """Identity fields used to name each offer in the scorecard and headline."""

    company: Extracted[str]
    job_title: Extracted[str]
    office_city: Extracted[str]


class StrategistLocation(ReadOnlyView):
    """The matched metro's display name."""

    metro_name: Optional[str] = None


class StrategistOffer(ReadOnlyView):
    """One offer's identity, plus how confident the parser was."""

    label: str = ""
    confidence: float = 0.0
    fields: StrategistFields
    location: StrategistLocation


class StrategistProfile(ReadOnlyView):
    """The user's scorecard weights."""

    weights: DecisionWeights


class DecisionView(ReadOnlyView):
    """Everything the Decision Strategist may read."""

    parsed_offers: dict[str, StrategistOffer]
    paychecks: Optional[PaycheckReport] = None
    city_budgets: Optional[CityBudgetReport] = None
    market_benchmarks: Optional[MarketReport] = None
    lifestyle_scores: Optional[LifestyleReport] = None
    user_profile: StrategistProfile
    degraded_agents: list[str] = Field(default_factory=list)
