"""Lifestyle Agent input view: each offer's metro plus the user's priorities and home city. No money at all."""

from __future__ import annotations

from typing import Optional

from backend.core.agent_base import ReadOnlyView
from backend.core.models import LifestylePriorities


class LifestyleLocation(ReadOnlyView):
    """The matched metro."""

    cbsa: Optional[str] = None
    metro_name: Optional[str] = None


class LifestyleOffer(ReadOnlyView):
    """One offer as the Lifestyle Agent sees it: only where it is."""

    location: LifestyleLocation


class LifestyleProfile(ReadOnlyView):
    """What the user cares about, and where family is."""

    priorities: LifestylePriorities
    home_city: Optional[str] = None


class LifestyleView(ReadOnlyView):
    """Everything the Lifestyle Agent may read."""

    parsed_offers: dict[str, LifestyleOffer]
    user_profile: LifestyleProfile
