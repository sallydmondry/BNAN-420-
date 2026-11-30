"""Paycheck Agent's loader: IRS, Tax Foundation and curated local tax tables (TY2026) + the KFF premium default."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Optional

from backend.core.config import PROCESSED_DIR
from backend.core.geo_text import normalize_state


@lru_cache(maxsize=1)
def tax_tables() -> dict[str, Any]:
    """The processed tax tables (federal, FICA, state, local, health premium default)."""
    return json.loads((PROCESSED_DIR / "tax_tables.json").read_text())


def _bracket_tax(income: float, brackets: list[dict[str, float]]) -> tuple[float, float]:
    """Progressive tax and marginal rate for ``income`` given [{'over': x, 'rate': r}, ...]."""
    if income <= 0 or not brackets:
        return 0.0, (brackets[0]["rate"] if brackets else 0.0)
    tax, marginal = 0.0, 0.0
    for i, b in enumerate(brackets):
        lo = b["over"]
        hi = brackets[i + 1]["over"] if i + 1 < len(brackets) else float("inf")
        if income > lo:
            tax += (min(income, hi) - lo) * b["rate"]
            marginal = b["rate"]
    return tax, marginal


@dataclass
class TaxComputation:
    """Full deterministic breakdown for one salary. Amounts are annual USD."""

    gross: float
    pretax_401k: float
    pretax_health: float
    federal_wages: float
    federal_taxable: float
    federal_tax: float
    federal_marginal: float
    ss_tax: float
    medicare_tax: float
    state: Optional[str]
    state_taxable: float
    state_tax: float
    state_marginal: float
    local_name: Optional[str]
    local_tax: float
    local_marginal: float
    total_tax: float
    take_home: float
    effective_rate: float
    marginal_rate: float
    lines: list[dict[str, Any]] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _state_tax(state: str, wages_for_state: float, st: dict[str, Any]) -> tuple[float, float, float, str]:
    """Return (tax, taxable_income, marginal, formula) applying Tax Foundation table + footnote rules."""
    if st.get("no_wage_tax") or not st.get("brackets"):
        return 0.0, 0.0, 0.0, f"{state} has no state income tax on wages"
    rules = st.get("rules", {})
    agi = wages_for_state
    std = float(st.get("std_deduction") or 0)
    ex = float(st.get("exemption") or 0)
    credit = float(st.get("credit") or 0)
    notes = []
    if "std_phaseout" in rules:
        r = rules["std_phaseout"]
        steps = max(0, math.ceil((agi - r["start"]) / r["per"])) if agi > r["start"] else 0
        std = max(r["floor"], r["base"] - steps * r["step"])
        notes.append(f"std deduction phased to ${std:,.0f}")
    if "std_phaseout_linear" in rules:
        r = rules["std_phaseout_linear"]
        frac = min(1.0, max(0.0, (agi - r["start"]) / (r["end"] - r["start"])))
        std = std * (1 - frac)
        notes.append(f"std deduction phased to ${std:,.0f}")
    if "exemption_phaseout" in rules:
        r = rules["exemption_phaseout"]
        steps = max(0, math.ceil((agi - r["start"]) / r["per"])) if agi > r["start"] else 0
        ex = max(0.0, ex - steps * r["step"])
        notes.append(f"exemption phased to ${ex:,.0f}")
    if "exemption_phaseout_linear" in rules:
        r = rules["exemption_phaseout_linear"]
        frac = min(1.0, max(0.0, (agi - r["start"]) / (r["end"] - r["start"])))
        ex = ex * (1 - frac)
    if "exemption_tiers" in rules:
        for cap, amt in rules["exemption_tiers"]:
            if agi <= cap:
                ex = float(amt)
                break
        notes.append(f"exemption ${ex:,.0f} for this AGI")
    if "exemption_cutoff" in rules and agi > rules["exemption_cutoff"]:
        ex = 0.0
    if "credit_cutoff" in rules and agi > rules["credit_cutoff"]:
        credit = 0.0
        notes.append("personal credit not allowed at this AGI")
    if "credit_phaseout" in rules:
        r = rules["credit_phaseout"]
        credit = max(0.0, credit - max(0.0, agi - r["start"]) * r["rate"])
        notes.append(f"credit phased to ${credit:,.0f}")
    taxable = max(0.0, agi - std - ex)
    brackets = [dict(b) for b in st["brackets"]]
    if "two_pct_recapture" in rules and len(brackets) > 1 and agi > rules["two_pct_recapture"]["start"]:
        r = rules["two_pct_recapture"]
        steps = math.ceil((agi - r["start"]) / r["per"])
        new_top = max(0.0, brackets[1]["over"] - steps * r["step"])
        brackets[1]["over"] = new_top
        notes.append(f"2% band reduced to ${new_top:,.0f}")
    tax, marginal = _bracket_tax(taxable, brackets)
    tax = max(0.0, tax - credit)
    formula = (
        f"(${agi:,.0f} state wages − ${std:,.0f} std deduction − ${ex:,.0f} exemption) = ${taxable:,.0f} "
        f"taxed on {state} 2026 single brackets" + (f" − ${credit:,.0f} credit" if credit else "")
    )
    if notes:
        formula += f" [{'; '.join(notes)}]"
    return tax, taxable, marginal, formula


def find_local(state: Optional[str], city: Optional[str]) -> Optional[dict[str, Any]]:
    """Curated local income tax entry for the office city, if any."""
    if not state or not city:
        return None
    c = city.strip().lower()
    for loc in tax_tables()["local"]["localities"]:
        if loc["state"] == state and c in [x.lower() for x in loc["cities"]]:
            return loc
    return None


def tax_for(
    state: Optional[str],
    city: Optional[str],
    income: float,
    contribution_401k_pct: float = 0.0,
    health_premium_annual: float = 0.0,
) -> TaxComputation:
    """Estimate 2026 taxes for a single filer with only W-2 wages, standard deduction, living in the office city.

    Order of operations: pre-tax 401(k) (capped at the IRS limit) and Sec. 125 health premiums reduce federal and
    state wages; health premiums (not 401(k)) reduce FICA wages; local tax base depends on the locality.
    """
    tt = tax_tables()
    fed, fica = tt["federal"], tt["federal"]["fica"]
    gross = max(0.0, float(income))
    k401 = min(gross * max(0.0, contribution_401k_pct) / 100.0, fed["k401_elective_limit"])
    health = min(max(0.0, health_premium_annual), gross - k401)
    fed_wages = gross - k401 - health
    fed_taxable = max(0.0, fed_wages - fed["standard_deduction"])
    fed_tax, fed_marg = _bracket_tax(fed_taxable, fed["brackets"])
    fica_wages = gross - health
    ss = min(fica_wages, fica["ss_wage_base"]) * fica["ss_rate"]
    medicare = (
        fica_wages * fica["medicare_rate"]
        + max(0.0, fica_wages - fica["addl_medicare_threshold"]) * fica["addl_medicare_rate"]
    )
    fica_marg = (fica["ss_rate"] if fica_wages < fica["ss_wage_base"] else 0) + fica["medicare_rate"]

    warnings: list[str] = []
    st_code = normalize_state(state) if state else None
    st_tax = st_taxable = st_marg = 0.0
    st_formula = "state unknown — state tax not included"
    if st_code and st_code in tt["state"]["states"]:
        sdata = tt["state"]["states"][st_code]
        st_wages = (gross - health) if sdata.get("rules", {}).get("taxes_401k") else fed_wages
        st_tax, st_taxable, st_marg, st_formula = _state_tax(st_code, st_wages, sdata)
    else:
        warnings.append("Office state not identified, so state income tax is excluded.")

    loc = find_local(st_code, city)
    local_tax = local_marg = 0.0
    local_name = None
    local_formula = ""
    if loc:
        local_name = loc["name"]
        base_kind = loc["base"]
        base = st_taxable if base_kind == "state_taxable" else (gross - health)
        if "brackets" in loc:
            local_tax, local_marg = _bracket_tax(base, loc["brackets"])
        elif "brackets_sum" in loc:
            for part in loc["brackets_sum"]:
                t, mr = _bracket_tax(base, part["brackets"])
                local_tax += t
                local_marg += mr
        elif base_kind != "head_tax":
            local_tax, local_marg = base * loc["rate"], loc["rate"]
        local_tax += float(loc.get("head_tax", 0) or 0)
        base_label = "state taxable income" if base_kind == "state_taxable" else "gross wages (401(k) not excluded)"
        local_formula = f"{local_name}: " + (
            f"${loc['head_tax']}/yr flat"
            if base_kind == "head_tax"
            else f"{base_label} ${base:,.0f} × rate(s)" + (f" + ${loc['head_tax']} flat" if loc.get("head_tax") else "")
        )

    total = fed_tax + ss + medicare + st_tax + local_tax
    take_home = gross - k401 - health - total
    fed_src = fed["sources"]
    lines = [
        {
            "label": "Pre-tax 401(k)",
            "annual": k401,
            "formula": f"{contribution_401k_pct:g}% × ${gross:,.0f} (cap ${fed['k401_elective_limit']:,.0f})",
            "source": fed_src[2] if len(fed_src) > 2 else None,
        },
        {
            "label": "Pre-tax health premium",
            "annual": health,
            "formula": "Section 125 premium you entered (or KFF 2025 average)",
            "source": {
                "name": tt["health_premium_default"]["source"],
                "url": tt["health_premium_default"]["url"],
                "data_year": "2025",
            },
        },
        {
            "label": "Federal income tax",
            "annual": fed_tax,
            "formula": f"(${fed_wages:,.0f} wages − ${fed['standard_deduction']:,.0f} standard deduction) = "
            f"${fed_taxable:,.0f} on 2026 single brackets",
            "source": fed_src[0],
        },
        {
            "label": "Social Security (6.2%)",
            "annual": ss,
            "formula": f"6.2% × ${min(fica_wages, fica['ss_wage_base']):,.0f} (wage base ${fica['ss_wage_base']:,.0f})",
            "source": fed_src[1],
        },
        {
            "label": "Medicare (1.45%)",
            "annual": medicare,
            "formula": f"1.45% × ${fica_wages:,.0f}" + (" + 0.9% over $200k" if fica_wages > 200000 else ""),
            "source": fed_src[1],
        },
        {
            "label": f"{st_code or 'State'} income tax",
            "annual": st_tax,
            "formula": st_formula,
            "source": tt["state"]["source"],
        },
    ]
    if loc:
        lines.append(
            {
                "label": "Local income tax",
                "annual": local_tax,
                "formula": local_formula,
                "source": {"name": f"{loc['name']} ({loc['verified']})", "url": loc["url"], "data_year": "2026"},
            }
        )
    assumptions = [
        "Tax year 2026, single filer, standard deduction, no other income, no dependents.",
        "You live in the office city, so resident state/local rates apply.",
        "State disability / paid-leave payroll contributions (0–1.3% in some states) are not included.",
        "Estimates for comparison only — not tax advice.",
    ]
    return TaxComputation(
        gross=gross,
        pretax_401k=k401,
        pretax_health=health,
        federal_wages=fed_wages,
        federal_taxable=fed_taxable,
        federal_tax=fed_tax,
        federal_marginal=fed_marg,
        ss_tax=ss,
        medicare_tax=medicare,
        state=st_code,
        state_taxable=st_taxable,
        state_tax=st_tax,
        state_marginal=st_marg,
        local_name=local_name,
        local_tax=local_tax,
        local_marginal=local_marg,
        total_tax=total,
        take_home=take_home,
        effective_rate=(total / gross) if gross else 0.0,
        marginal_rate=fed_marg + fica_marg + st_marg + local_marg,
        lines=lines,
        assumptions=assumptions,
        warnings=warnings,
    )


def health_premium_default_monthly() -> float:
    """KFF 2025 average employee contribution for single coverage, per month."""
    return float(tax_tables()["health_premium_default"]["monthly"])
