"""Paycheck Agent input view: an offer's pay terms and tax location, plus the user's pay assumptions."""

from __future__ import annotations

from typing import Optional

from backend.core.agent_base import ReadOnlyView
from backend.core.models import EquityGrant, Extracted, Match401k


class PaycheckFields(ReadOnlyView):
    """Only the pay terms of a parsed offer (no company, title or letter text)."""

    base_salary: Extracted[float]
    signing_bonus: Extracted[float]
    bonus_target_pct: Extracted[float]
    bonus_target_amount: Extracted[float]
    match_401k: Extracted[Match401k]
    hsa_employer_annual: Extracted[float]
    health_premium_monthly: Extracted[float]
    relocation: Extracted[float]
    equity: Extracted[EquityGrant]


class PaycheckLocation(ReadOnlyView):
    """Where income tax is owed (the office city, or the remote home base)."""

    state: Optional[str] = None
    city: Optional[str] = None


class PaycheckOffer(ReadOnlyView):
    """One offer as the Paycheck Agent sees it."""

    fields: PaycheckFields
    location: PaycheckLocation


class PaycheckProfile(ReadOnlyView):
    """The user's pay assumptions."""

    contribution_401k_pct: float
    health_premium_monthly: Optional[float] = None
    bonus_payout_pct: float
    annual_raise_pct: float


class PaycheckView(ReadOnlyView):
    """Everything the Paycheck Agent may read."""

    parsed_offers: dict[str, PaycheckOffer]
    user_profile: PaycheckProfile
