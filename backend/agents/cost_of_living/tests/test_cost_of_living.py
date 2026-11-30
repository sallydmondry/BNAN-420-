"""Cost of Living Agent: rent scenarios, price scaling, fixed costs, and the other-housing alternative."""

import asyncio

import pytest

from backend.agents.cost_of_living import tools
from backend.agents.cost_of_living.agent import AGENT
from backend.agents.cost_of_living.models import BudgetLocation, BudgetOffer, BudgetProfile, CostOfLivingView
from backend.data.loaders import housing_prices as L

AUSTIN, DENVER = "12420", "19740"


def test_budget_roommates_splits_rent():
    alone = tools.compute_budget("A", AUSTIN, "Austin", "alone")
    shared = tools.compute_budget("A", AUSTIN, "Austin", "roommates", 1)
    assert alone.computed and shared.computed
    assert shared.rent_monthly == pytest.approx(L.rent_for(AUSTIN, 2).unit_rent / 2, abs=0.01)
    assert shared.bedrooms == 2 and shared.share_divisor == 2
    assert all(line.source is not None and line.formula for line in alone.lines)


def test_rent_adjust():
    b0 = tools.compute_budget("A", DENVER, "Denver")
    b1 = tools.compute_budget("A", DENVER, "Denver", rent_adjust_pct=10)
    assert b1.rent_monthly == pytest.approx(b0.rent_monthly * 1.1, abs=0.02)


def test_unknown_city_not_computed():
    assert not tools.compute_budget("A", None, None).computed


def test_agent_adds_fixed_costs_and_prices_the_other_housing_choice():
    view = CostOfLivingView(
        parsed_offers={"A": BudgetOffer(location=BudgetLocation(cbsa=DENVER, metro_name="Denver, CO"))},
        user_profile=BudgetProfile(
            housing="alone", roommates=1, rent_adjust_pct=0, student_loan_monthly=300, extras_monthly=50
        ),
    )
    b = asyncio.run(AGENT.run(view)).budgets[0]
    assert b.loans_monthly == 300 and b.extras_monthly == 50
    assert b.all_in_monthly == pytest.approx(b.total_monthly + 350, abs=0.01)
    assert {line.key for line in b.lines} >= {"rent", "loans", "extras"}
    assert b.alternative is not None and b.alternative.housing == "roommates"
    assert b.alternative.rent_monthly < b.rent_monthly
