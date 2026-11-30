"""Cost of Living Agent's exclusive knowledge: rent (Zillow ZORI × Census ACS) and prices (BLS CE × BEA RPP)."""

from __future__ import annotations

from typing import Optional

from backend.core.models import BudgetLine, CityBudget, SourceRef
from backend.data.loaders import housing_prices as L


def _ce_source() -> SourceRef:
    ce = L.consumer_expenditure()
    return SourceRef(
        name=f"BLS Consumer Expenditure Survey {ce['year']} × BEA Regional Price Parities",
        data_year=str(ce["year"]),
        url="https://www.bls.gov/cex/tables.htm",
    )


def compute_budget(
    offer_id: str,
    cbsa: Optional[str],
    metro_name: Optional[str],
    housing: str = "alone",
    roommates: int = 1,
    rent_adjust_pct: float = 0.0,
) -> CityBudget:
    """Monthly city budget: market rent (your share) + living costs scaled by local prices.

    Living costs = BLS CE national mean annual spending for a one-person household × BEA Regional Price
    Parity for the matching category (goods, services, utilities, or all items) ÷ 100 ÷ 12.
    """
    if not cbsa:
        return CityBudget(offer_id=offer_id, computed=False, metro_name=metro_name)
    rpp = L.rpp_for(cbsa)
    sharers = 1 if housing == "alone" else max(1, min(3, roommates)) + 1
    bedrooms = 1 if sharers == 1 else min(4, sharers)
    rent = L.rent_for(cbsa, bedrooms)
    if rpp is None or rent is None:
        return CityBudget(offer_id=offer_id, computed=False, cbsa=cbsa, metro_name=metro_name)

    adj = 1 + rent_adjust_pct / 100.0
    my_rent = rent.unit_rent / sharers * adj
    rent_formula = rent.formula
    if sharers > 1:
        rent_formula += f"; ÷ {sharers} people sharing"
    if rent_adjust_pct:
        rent_formula += f"; adjusted {rent_adjust_pct:+g}% (your what-if)"
    if sharers > 1 or rent_adjust_pct:
        rent_formula += f" = ${my_rent:,.0f}/mo"

    ce = L.consumer_expenditure()["annual"]
    ce_src = _ce_source()
    rpp_year = rpp["year"]
    util_key = f"utilities_{min(4, sharers)}p"
    cats = [
        ("groceries", "Groceries", ce["food_home"], "rpp_goods", "goods", 1),
        ("transportation", "Transportation", ce["transportation"], "rpp_all", "all items", 1),
        ("utilities", "Utilities & phone", ce[util_key], "rpp_utilities", "utilities", sharers),
        ("dining_fun", "Dining out & entertainment", ce["food_away"] + ce["entertainment"], "rpp_other", "services", 1),
        ("personal", "Clothing & personal care", ce["apparel"] + ce["personal_care"], "rpp_goods", "goods", 1),
    ]
    lines = [
        BudgetLine(
            key="rent",
            label="Rent (your share)" if sharers > 1 else "Rent (1-bedroom)",
            monthly=round(my_rent, 2),
            formula=rent_formula,
            source=rent.sources[0],
        )
    ]
    living = 0.0
    for key, label, annual, rkey, rname, divisor in cats:
        idx = rpp[rkey]
        monthly = annual * idx / 100.0 / 12.0 / divisor
        living += monthly
        hh = f"{sharers}-person household ÷ {sharers}" if divisor > 1 else "one-person household"
        formula = f"BLS CE ${annual:,.0f}/yr ({hh}) × BEA RPP {rname} {idx:.1f} ÷ 100 ÷ 12 = ${monthly:,.0f}/mo"
        lines.append(
            BudgetLine(
                key=key,
                label=label,
                monthly=round(monthly, 2),
                formula=formula,
                source=SourceRef(name=f"{ce_src.name} ({rpp_year} RPP)", data_year=ce_src.data_year, url=ce_src.url),
            )
        )
    return CityBudget(
        offer_id=offer_id,
        cbsa=cbsa,
        metro_name=metro_name,
        housing=housing,
        bedrooms=bedrooms,
        share_divisor=sharers,
        rent_adjust_pct=rent_adjust_pct,
        rent_monthly=round(my_rent, 2),
        living_costs_monthly=round(living, 2),
        total_monthly=round(my_rent + living, 2),
        lines=lines,
        rpp_all=rpp["rpp_all"],
        rpp_housing=rpp["rpp_housing"],
        zori_typical_rent=round(rent.zori_latest, 2),
        zori_yoy_pct=round(rent.zori_yoy_pct, 2),
    )


def add_fixed_costs(b: CityBudget, loans: float, extras: float) -> None:
    """Add the user's own fixed monthly costs (same in every city) as labeled budget lines."""
    b.loans_monthly, b.extras_monthly = loans, extras
    b.all_in_monthly = round(b.total_monthly + loans + extras, 2)
    if loans:
        b.lines.append(
            BudgetLine(
                key="loans",
                label="Student loans",
                monthly=round(loans, 2),
                formula="You entered this; it is the same in every city",
            )
        )
    if extras:
        b.lines.append(
            BudgetLine(
                key="extras",
                label="Other fixed costs",
                monthly=round(extras, 2),
                formula="You entered this; it is the same in every city",
            )
        )
