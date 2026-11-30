"""Cost of Living Agent input view: each offer's metro, plus the user's housing choice and fixed costs."""

from __future__ import annotations

from typing import Literal, Optional

from backend.core.agent_base import ReadOnlyView


class BudgetLocation(ReadOnlyView):
    """The supported metro the Offer Parser matched (no company, title or pay)."""

    cbsa: Optional[str] = None
    metro_name: Optional[str] = None


class BudgetOffer(ReadOnlyView):
    """One offer as the Cost of Living Agent sees it: only where it is."""

    location: BudgetLocation


class BudgetProfile(ReadOnlyView):
    """Housing choice, the rent what-if, and fixed monthly costs that follow the user to any city."""

    housing: Literal["alone", "roommates"]
    roommates: int
    rent_adjust_pct: float
    student_loan_monthly: float
    extras_monthly: float


class CostOfLivingView(ReadOnlyView):
    """Everything the Cost of Living Agent may read."""

    parsed_offers: dict[str, BudgetOffer]
    user_profile: BudgetProfile
