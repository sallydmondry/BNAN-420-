"""Decision Strategist: scorecard, what-ifs through the orchestrator, sensitivity, and the text guard."""

import asyncio

from backend.agents.decision_strategist import tools
from backend.core.guards import check_dollars, collect_numbers, dollar_figures
from backend.core.models import UserProfile
from backend.orchestrator.pipeline import recalculate, run_pipeline
from backend.tests.run_pipeline_eval import load_samples, sample_inputs


def _state(sample_id):
    s = next(x for x in load_samples()["samples"] if x["id"] == sample_id)
    return asyncio.run(run_pipeline("t-" + sample_id, UserProfile(**s["profile"]), sample_inputs(s), {}))


def _by_id(rows):
    return sorted(rows, key=lambda x: x.offer_id)


def test_dollar_parsing_and_guard():
    assert dollar_figures("costs $1,234.50 and $85K or $1.2M") == [1234.5, 85_000, 1_200_000]
    assert check_dollars("You keep $1,380 a month.", [1382.4]) == []
    assert check_dollars("You keep $9,999 a month.", [1382.4]) == [9999]


def test_bigger_salary_can_lose():
    d = _state("finance-nyc-clt").decision
    nyc = next(r for r in d.scorecard if r.metro_name.startswith("New York"))
    clt = next(r for r in d.scorecard if r.metro_name.startswith("Charlotte"))
    assert nyc.base_salary > clt.base_salary
    assert d.winner == clt.offer_id and clt.left_over_monthly > nyc.left_over_monthly
    assert "even though" in d.headline


def test_money_left_over_is_take_home_minus_budget():
    st = _state("data-3way")
    for r in st.decision.scorecard:
        b = next(x for x in st.city_budgets.budgets if x.offer_id == r.offer_id)
        p = next(x for x in st.paychecks.results if x.offer_id == r.offer_id)
        assert (
            r.left_over_monthly == round(p.take_home_monthly - b.all_in_monthly, 2)
            or abs(r.left_over_monthly - (p.take_home_monthly - b.all_in_monthly)) < 0.02
        )


def test_recalculate_matches_pipeline_and_is_stateless():
    st = _state("tech-aus-sf")
    r = asyncio.run(recalculate(st.recalc_context))
    for a, b in zip(_by_id(r.decision.scorecard), _by_id(st.decision.scorecard), strict=False):
        assert a.left_over_monthly == b.left_over_monthly and a.total_score == b.total_score
    r2 = asyncio.run(recalculate(st.recalc_context, {"housing": "alone"}))
    assert all(
        x.rent_monthly > y.rent_monthly
        for x, y in zip(_by_id(r2.decision.scorecard), _by_id(r.decision.scorecard), strict=False)
    )


def test_weights_change_winner_or_not_consistently():
    st = _state("data-3way")
    money_only = asyncio.run(
        recalculate(
            st.recalc_context,
            {"weights": {"money_left_over": 100, "total_comp": 0, "lifestyle": 0, "market_position": 0, "culture": 0}},
        )
    ).decision
    best_money = max(money_only.scorecard, key=lambda r: r.left_over_monthly)
    assert money_only.winner == best_money.offer_id


def test_sensitivity_and_generated_text_have_no_new_dollars():
    st = _state("accounting-chi-dal")
    d = st.decision
    assert {s.lever for s in d.sensitivity} >= {
        "housing",
        "rent",
        "bonus_payout",
        "contribution_401k",
        "loans",
        "weights",
    }
    allowed = collect_numbers(st.model_dump()) + tools.derived_numbers(d.scorecard)
    for t in st.paychecks.results:  # sums the Paycheck Agent itself allows (FICA total, pre-tax total)
        allowed += [t.social_security_tax + t.medicare_tax, t.pretax_401k + t.pretax_health]
    texts = (
        [d.headline, d.recommendation, *d.reasoning, st.negotiation.email.body]
        + [r.explanation for r in st.paychecks.results]
        + [b.explanation for b in st.city_budgets.budgets]
    )
    for text in texts:
        assert check_dollars(text, allowed) == [], text
