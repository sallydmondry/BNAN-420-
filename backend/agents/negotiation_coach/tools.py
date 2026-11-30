"""Negotiation Coach's exclusive knowledge: the negotiation playbook (which asks fit which gaps). No datasets."""

from __future__ import annotations

from typing import Optional

from backend.core.models import OfferFields

QUESTION_LIMIT = 6


def missing_term_questions(f: OfferFields) -> list[str]:
    """Questions for a recruiter, driven by what the letter did NOT state."""
    q: list[str] = []
    if not f.base_salary.known:
        q.append("What is the base salary for this role, and how often is it paid?")
    if not f.bonus_target_pct.known and not f.bonus_target_amount.known:
        if f.bonus_target_pct.note and "Discretionary" in f.bonus_target_pct.note:
            q.append("What has the discretionary bonus typically paid out for first-year hires?")
        else:
            q.append("Is this role eligible for an annual bonus? If so, what's the target and how is it decided?")
    if not f.match_401k.known:
        q.append("Does the 401(k) include an employer match? What's the formula and vesting schedule?")
    if not f.health_premium_monthly.known:
        q.append("What would my monthly health insurance premium be for single coverage?")
    if f.pto_unlimited:
        q.append("With unlimited PTO, how many days do people on the team typically take?")
    elif not f.pto_days.known:
        q.append("How many paid time off days and holidays does the role include?")
    if not f.work_arrangement.known:
        q.append("Is the role on-site, hybrid, or remote?")
    if f.equity.known:
        q.append("How was the equity grant valued, and what is the vesting schedule?")
    if not f.relocation.known:
        q.append("Is relocation assistance available?")
    if not f.start_date.known:
        q.append("What start dates are possible?")
    q.append("When are salary reviews, and what's a typical first-year raise?")
    return q[:QUESTION_LIMIT]


def talking_points(percentile: Optional[float]) -> list[str]:
    """How hard to push on base pay, given where it sits in local wages (from the Market Agent)."""
    if percentile is None:
        return ["No local wage benchmark was available, so lead with the competing offer or the missing extras."]
    if percentile < 25:
        return [
            "Your base is below the 25th percentile of local pay for the role. That is a fair, data-backed "
            "reason to ask for more base salary."
        ]
    if percentile < 50:
        return [
            "Your base is below the local median, which is typical for entry level, so there is some room to "
            "ask for more base salary."
        ]
    return [
        "Your base is at or above the local median, so it's a strong offer. Negotiate on a signing bonus or "
        "start date rather than base."
    ]


def package_asks(f: OfferFields, below_median: bool) -> list[str]:
    """Which parts of the package to ask about: base when it is below the local median, plus missing extras."""
    asks: list[str] = []
    if below_median:
        asks.append("the base salary")
    if not f.signing_bonus.known or not f.signing_bonus.value:
        asks.append("a signing bonus")
    if not f.relocation.known:
        asks.append("relocation support")
    if not asks:
        asks.append("any flexibility in the overall package")
    return asks
