"""Decision Strategist's exclusive knowledge: the scoring weights and the scoring formula. No datasets.

Component scores (0–100):
  * money_left_over: 100 for the offer with the most money left over each month, minus 10 points for every
    $100/month behind it (floor 0).
  * total_comp: 3-year total compensation as a share of the best offer's (100 × comp ÷ best comp).
    Proportional on purpose: salary already drives money left over, so comp shouldn't count it twice.
  * lifestyle: the Lifestyle Agent's fit score (already 0–100).
  * market_position: the salary's percentile within BLS OEWS wages for the role and metro (Market Agent).
  * culture: simulated/pasted review rating mapped from 1–5 stars onto 0–100 (Market Agent).
The total is the weighted average using the user's weights (normalized to sum to 1). When one offer is
missing a component the others have, it gets a neutral 50 for it and the gap is listed in ``missing``.
"""

from __future__ import annotations

from typing import Optional

from backend.core.models import ComponentScore, DecisionWeights, ScorecardRow
from backend.core.money import usd_abs

TIE_POINTS = 2.0
MONEY_STEP = 100.0

COMPONENTS = [
    ("money_left_over", "Money left over"),
    ("total_comp", "Total compensation (3 yr)"),
    ("lifestyle", "Lifestyle fit"),
    ("market_position", "Market position"),
    ("culture", "Culture (simulated reviews)"),
]


def _relative(values: list[Optional[float]], step: float) -> list[Optional[float]]:
    """100 for the best value, minus 10 points per ``step`` behind it (floor 0)."""
    known = [v for v in values if v is not None]
    if not known:
        return [None] * len(values)
    best = max(known)
    return [None if v is None else max(0.0, 100.0 - 10.0 * (best - v) / step) for v in values]


def _proportional(values: list[Optional[float]]) -> list[Optional[float]]:
    """100 × value ÷ best value."""
    known = [v for v in values if v is not None and v > 0]
    if not known:
        return [None] * len(values)
    best = max(known)
    return [None if v is None else max(0.0, 100.0 * v / best) for v in values]


def score_rows(rows: list[ScorecardRow], weights: DecisionWeights) -> None:
    """Fill ``components``, ``total_score`` and ``rank`` on each row in place."""
    raw: dict[str, list[Optional[float]]] = {
        "money_left_over": _relative([r.left_over_monthly for r in rows], MONEY_STEP),
        "total_comp": _proportional([r.comp_3yr for r in rows]),
        "lifestyle": [r.lifestyle_score for r in rows],
        "market_position": [
            None if r.market_percentile is None else max(0.0, min(100.0, r.market_percentile)) for r in rows
        ],
        "culture": [None if r.culture_rating is None else (r.culture_rating - 1) / 4 * 100 for r in rows],
    }
    wmap = weights.model_dump()
    active = [k for k, _ in COMPONENTS if any(v is not None for v in raw[k]) and wmap[k] > 0]
    wsum = sum(wmap[k] for k in active) or 1.0
    labels = dict(COMPONENTS)
    for i, r in enumerate(rows):
        comps = []
        for k in active:
            s = raw[k][i]
            basis = _basis(k, r)
            if s is None:
                s = 50.0
                basis = "not available for this offer — neutral 50"
                if labels[k] not in r.missing:
                    r.missing.append(labels[k])
            comps.append(
                ComponentScore(key=k, label=labels[k], score=round(s, 1), weight=round(wmap[k] / wsum, 4), basis=basis)
            )
        r.components = comps
        r.total_score = round(sum(c.score * c.weight for c in comps), 1) if comps else None
    order = sorted(range(len(rows)), key=lambda i: -(rows[i].total_score or -1))
    for rank, i in enumerate(order, 1):
        rows[i].rank = rank


def _basis(key: str, r: ScorecardRow) -> str:
    """One-line reason shown under a component score."""
    if key == "money_left_over" and r.left_over_monthly is not None:
        return (
            f"{usd_abs(r.left_over_monthly)}/mo left over"
            if r.left_over_monthly >= 0
            else f"{usd_abs(r.left_over_monthly)}/mo short"
        )
    if key == "total_comp" and r.comp_3yr is not None:
        return f"{usd_abs(r.comp_3yr)} over 3 years"
    if key == "lifestyle" and r.lifestyle_score is not None:
        return f"fit score {r.lifestyle_score:.0f}/100"
    if key == "market_position" and r.market_percentile is not None:
        return f"~{r.market_percentile:.0f}th percentile of local pay for the role"
    if key == "culture" and r.culture_rating is not None:
        return f"{r.culture_rating:.1f}/5 average (SIMULATED reviews)"
    return ""


def winner_of(rows: list[ScorecardRow]) -> tuple[Optional[str], bool]:
    """(winning offer id, is_tie). A tie is a top-two gap under TIE_POINTS."""
    ranked = sorted([r for r in rows if r.total_score is not None], key=lambda r: -r.total_score)  # type: ignore[operator]
    if not ranked:
        return None, False
    if len(ranked) > 1 and ranked[0].total_score - ranked[1].total_score < TIE_POINTS:  # type: ignore[operator]
        return ranked[0].offer_id, True
    return ranked[0].offer_id, False


def headline(rows: list[ScorecardRow], winner: Optional[str], tie: bool) -> tuple[str, Optional[float]]:
    """One-sentence verdict that leads with money left over (the product's core message)."""
    if winner is None:
        return "Not enough information to compare these offers yet.", None
    ranked = sorted(rows, key=lambda r: r.rank or 99)
    top, others = ranked[0], ranked[1:]
    if not others:
        return f"{top.label} is the only offer with enough data to score.", None
    second = others[0]
    adv = None
    if top.left_over_monthly is not None and second.left_over_monthly is not None:
        adv = round(top.left_over_monthly - second.left_over_monthly, 2)
    if tie:
        return (
            f"It's close: {top.label} ({top.company}) and {second.label} ({second.company}) score within "
            f"{TIE_POINTS:g} points of each other, so your priorities should decide."
        ), adv
    pay = sorted([r for r in rows if r.base_salary is not None], key=lambda r: -(r.base_salary or 0))
    by_money = sorted([r for r in rows if r.left_over_monthly is not None], key=lambda r: -(r.left_over_monthly or 0))
    name = f"{top.label} ({top.company}, {top.metro_name})"
    if (
        pay
        and by_money
        and by_money[0].offer_id == top.offer_id
        and pay[0].offer_id != top.offer_id
        and adv is not None
    ):
        gap = (pay[0].base_salary or 0) - (top.base_salary or 0)
        return (
            f"{name} leaves you {usd_abs(adv)} more per month after taxes, rent and living costs, even though "
            f"{pay[0].label} pays {usd_abs(gap)} more in base salary."
        ), adv
    if adv is not None and adv > 0:
        return (
            f"{name} comes out ahead and leaves you {usd_abs(adv)} more per month after taxes, rent and living costs.",
            adv,
        )
    if adv is not None and adv < 0:
        return (
            f"{name} ranks first on your priorities, even though {second.label} leaves {usd_abs(adv)} more per "
            f"month after costs."
        ), adv
    return f"{name} ranks first on your weighted scorecard.", adv


def derived_numbers(rows: list[ScorecardRow]) -> list[float]:
    """Pairwise gaps the engine computes (salary, take-home, rent, taxes, left over, comp) — allowed in text."""
    out: list[float] = []
    keys = (
        "base_salary",
        "take_home_monthly",
        "rent_monthly",
        "taxes_monthly",
        "left_over_monthly",
        "comp_1yr",
        "comp_3yr",
        "living_costs_monthly",
    )
    for i, a in enumerate(rows):
        for b in rows[i + 1 :]:
            for k in keys:
                x, y = getattr(a, k), getattr(b, k)
                if x is not None and y is not None:
                    out.append(abs(x - y))
    return out
