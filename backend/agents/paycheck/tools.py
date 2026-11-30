"""Paycheck Agent's exclusive knowledge: tax tables and pay arithmetic.

Nothing here calls an LLM. Every tax line carries a ``formula`` and ``source``.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.agents.paycheck.models import PaycheckFields
from backend.core.models import Match401k, Paycheck, SourceRef, TaxLine
from backend.data.loaders import tax_tables as L


def annual_salary(fields: PaycheckFields) -> Optional[float]:
    """Annual base pay as handed over by the Offer Parser (it annualizes hourly pay)."""
    return float(fields.base_salary.value) if fields.base_salary.known else None  # type: ignore[arg-type]


def expected_bonus(fields: PaycheckFields, salary: float, payout_pct: float) -> float:
    """Target bonus × the share the user expects to be paid (0 when no bonus is stated)."""
    if fields.bonus_target_amount.known:
        target = float(fields.bonus_target_amount.value)  # type: ignore[arg-type]
    elif fields.bonus_target_pct.known:
        target = salary * float(fields.bonus_target_pct.value) / 100.0  # type: ignore[arg-type]
    else:
        return 0.0
    return target * payout_pct / 100.0


def employer_match(match: Optional[Match401k], salary: float, contribution_pct: float) -> float:
    """Employer 401(k) dollars for a year, given the plan formula and the employee's contribution %.

    Tiers are applied in order: e.g. 100% of the first 3% then 50% of the next 2%.
    Non-elective (safe-harbor) contributions are paid regardless of the employee's contribution.
    """
    if match is None or salary <= 0:
        return 0.0
    remaining = max(0.0, contribution_pct)
    pct = 0.0
    for t in match.tiers:
        used = min(remaining, t.on_pct)
        pct += used * t.rate
        remaining -= used
        if remaining <= 0:
            break
    dollars = salary * (pct + match.nonelective_pct) / 100.0
    if match.annual_cap is not None:
        dollars = min(dollars, match.annual_cap)
    return dollars


def max_match_contribution_pct(match: Optional[Match401k]) -> float:
    """Smallest contribution % that captures the full employer match."""
    if match is None:
        return 0.0
    return sum(t.on_pct for t in match.tiers)


def compensation(
    fields: PaycheckFields, contribution_pct: float, bonus_payout_pct: float, annual_raise_pct: float
) -> dict[str, Any]:
    """Year-1 and 3-year total compensation with a labeled breakdown.

    Year 1 = base + signing + expected bonus + employer 401(k) + employer HSA + relocation + equity/vesting years.
    3-year = base grows by the user's raise assumption each year; bonus, match and HSA recur; signing and
    relocation are one-time; equity counts only the portion vested within 3 years.
    """
    salary = annual_salary(fields)
    if salary is None:
        return {"comp_1yr": None, "comp_3yr": None, "breakdown": {}, "match_annual": None, "salary": None}
    match = fields.match_401k.value if fields.match_401k.known else None
    signing = float(fields.signing_bonus.value) if fields.signing_bonus.known else 0.0  # type: ignore[arg-type]
    reloc = float(fields.relocation.value) if fields.relocation.known else 0.0  # type: ignore[arg-type]
    hsa = float(fields.hsa_employer_annual.value) if fields.hsa_employer_annual.known else 0.0  # type: ignore[arg-type]
    eq_year = 0.0
    eq_3yr = 0.0
    if fields.equity.known and fields.equity.value and fields.equity.value.value_usd:
        eq = fields.equity.value
        years = eq.vesting_years or 4.0
        eq_year = eq.value_usd / years  # type: ignore[operator]
        eq_3yr = eq.value_usd * min(3.0, years) / years  # type: ignore[operator]
    raise_f = 1 + annual_raise_pct / 100.0
    bonus1 = expected_bonus(fields, salary, bonus_payout_pct)
    match1 = employer_match(match, salary, contribution_pct)
    breakdown = {
        "base": salary,
        "signing_bonus": signing,
        "expected_bonus": bonus1,
        "employer_401k": match1,
        "employer_hsa": hsa,
        "relocation": reloc,
        "equity_per_year": eq_year,
    }
    comp_1yr = sum(breakdown.values())
    comp_3yr = signing + reloc + eq_3yr
    for y in range(3):
        s = salary * raise_f**y
        comp_3yr += s + expected_bonus(fields, s, bonus_payout_pct) + employer_match(match, s, contribution_pct) + hsa
    return {
        "comp_1yr": comp_1yr,
        "comp_3yr": comp_3yr,
        "breakdown": breakdown,
        "match_annual": match1,
        "salary": salary,
    }


def health_premium_monthly(fields: PaycheckFields, user_value: Optional[float]) -> tuple[float, str]:
    """Pre-tax employee health premium: user value > offer value > KFF national average."""
    if user_value is not None:
        return float(user_value), "you entered"
    if fields.health_premium_monthly.known:
        return float(fields.health_premium_monthly.value), "stated in offer"  # type: ignore[arg-type]
    return L.health_premium_default_monthly(), "KFF 2025 national average (not stated in offer)"


def compute_tax(
    offer_id: str,
    salary: Optional[float],
    state: Optional[str],
    city: Optional[str],
    contribution_401k_pct: float,
    health_monthly: float,
) -> Paycheck:
    """Federal, FICA, state and local tax for one offer, with per-line formulas and sources."""
    if salary is None or salary <= 0:
        return Paycheck(
            offer_id=offer_id,
            computed=False,
            assumptions=["Salary not stated in offer, so taxes could not be computed."],
        )
    c = L.tax_for(state, city, salary, contribution_401k_pct, health_monthly * 12)
    lines = []
    for ln in c.lines:
        src = ln.get("source")
        lines.append(
            TaxLine(
                label=ln["label"],
                annual=round(ln["annual"], 2),
                formula=ln["formula"],
                source=SourceRef(name=src["name"], data_year=str(src.get("data_year", "")), url=src.get("url"))
                if src
                else None,
            )
        )
    return Paycheck(
        offer_id=offer_id,
        gross_salary=round(c.gross, 2),
        pretax_401k=round(c.pretax_401k, 2),
        pretax_health=round(c.pretax_health, 2),
        federal_taxable_income=round(c.federal_taxable, 2),
        federal_tax=round(c.federal_tax, 2),
        social_security_tax=round(c.ss_tax, 2),
        medicare_tax=round(c.medicare_tax, 2),
        state_tax=round(c.state_tax, 2),
        state_taxable_income=round(c.state_taxable, 2),
        local_tax=round(c.local_tax, 2),
        local_tax_name=c.local_name,
        total_tax=round(c.total_tax, 2),
        take_home_annual=round(c.take_home, 2),
        take_home_monthly=round(c.take_home / 12, 2),
        effective_rate=round(c.effective_rate, 4),
        marginal_rate=round(c.marginal_rate, 4),
        lines=lines,
        assumptions=c.assumptions + c.warnings,
    )
