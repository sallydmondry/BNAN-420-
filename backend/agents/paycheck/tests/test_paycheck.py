"""Paycheck Agent: taxes vs. an independent worksheet, match formulas, total comp, sensitivity scenarios."""

import asyncio
import json

import pytest

from backend.agents.paycheck import tools
from backend.agents.paycheck.agent import AGENT, price_offer
from backend.agents.paycheck.models import (
    PaycheckFields,
    PaycheckLocation,
    PaycheckOffer,
    PaycheckProfile,
    PaycheckView,
)
from backend.core.config import SAMPLES_DIR
from backend.core.models import Extracted, Match401k, MatchTier, OfferFields
from backend.data.loaders import tax_tables as L

GT = json.loads((SAMPLES_DIR / "ground_truth.json").read_text())


def pay_fields(**kw: Extracted) -> PaycheckFields:
    """PaycheckFields with everything not given marked not stated."""
    f = OfferFields(**kw)
    return PaycheckFields(**{k: getattr(f, k) for k in PaycheckFields.model_fields})


PROFILE = PaycheckProfile(contribution_401k_pct=6, health_premium_monthly=120, bonus_payout_pct=100, annual_raise_pct=3)


@pytest.mark.parametrize("key", sorted(GT["offers"]))
def test_take_home_matches_independent_worksheet(key):
    o = GT["offers"][key]
    f, th = o["fields"], o["take_home"]
    c = L.tax_for(f["office_state"], f["office_city"], f["base_salary"], 6, 1440)
    assert c.take_home == pytest.approx(th["take_home_annual"], abs=0.02)
    assert c.federal_tax == pytest.approx(th["federal_tax"], abs=0.02)
    assert c.state_tax == pytest.approx(th["state_tax"], abs=0.02)
    assert c.local_tax == pytest.approx(th["local_tax"], abs=0.02)


def test_tiered_match():
    m = Match401k(tiers=[MatchTier(rate=1.0, on_pct=3), MatchTier(rate=0.5, on_pct=2)])
    assert tools.employer_match(m, 100_000, 6) == pytest.approx(4_000)  # 3% + 1%
    assert tools.employer_match(m, 100_000, 4) == pytest.approx(3_500)  # 3% + 0.5%
    assert tools.employer_match(m, 100_000, 0) == 0
    assert tools.max_match_contribution_pct(m) == 5


def test_safe_harbor_paid_without_contribution():
    m = Match401k(nonelective_pct=3)
    assert tools.employer_match(m, 70_000, 0) == pytest.approx(2_100)


def test_unknown_salary_not_computed():
    r = price_offer(
        "A", PaycheckOffer(fields=pay_fields(), location=PaycheckLocation(state="TX", city="Austin")), PROFILE
    )
    assert not r.computed and r.comp_1yr is None and r.scenarios == []


def test_comp_includes_one_time_and_equity():
    f = pay_fields(
        base_salary=Extracted(value=100_000.0, status="stated"),
        signing_bonus=Extracted(value=10_000.0, status="stated"),
        bonus_target_pct=Extracted(value=10.0, status="stated"),
    )
    c = tools.compensation(f, contribution_pct=0, bonus_payout_pct=50, annual_raise_pct=3)
    assert c["comp_1yr"] == pytest.approx(100_000 + 10_000 + 5_000)
    assert c["comp_3yr"] > 3 * 100_000


def test_scenarios_reprice_take_home_and_comp():
    f = pay_fields(
        base_salary=Extracted(value=80_000.0, status="stated"),
        bonus_target_pct=Extracted(value=10.0, status="stated"),
        match_401k=Extracted(value=Match401k(tiers=[MatchTier(rate=1.0, on_pct=4)]), status="stated"),
    )
    r = price_offer("A", PaycheckOffer(fields=f, location=PaycheckLocation(state="CO", city="Denver")), PROFILE)
    sc = {(s.lever, s.value): s for s in r.scenarios}
    assert (
        sc[("contribution_401k", 0.0)].take_home_monthly
        > r.take_home_monthly
        > sc[("contribution_401k", 15.0)].take_home_monthly
    )
    assert sc[("bonus_payout", 0.0)].comp_3yr < r.comp_3yr < sc[("bonus_payout", 150.0)].comp_3yr
    assert sc[("bonus_payout", 0.0)].take_home_monthly == r.take_home_monthly  # bonus isn't in the paycheck model


def test_agent_runs_alone_on_its_view():
    view = PaycheckView(
        parsed_offers={
            "A": PaycheckOffer(
                fields=pay_fields(base_salary=Extracted(value=70_000.0, status="stated")),
                location=PaycheckLocation(state="TX", city="Austin"),
            )
        },
        user_profile=PROFILE,
    )
    out = asyncio.run(AGENT.run(view))
    assert out.agent == "paycheck" and out.results[0].computed and out.results[0].state_tax == 0
    assert "Take-home" in out.summary
