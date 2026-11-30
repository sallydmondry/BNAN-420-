"""The 10 QA edge cases from the original build, re-run against the 7-agent pipeline."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from backend.core.config import SAMPLES_DIR
from backend.core.models import ManualOfferForm, RawOffer, UserProfile
from backend.main import app
from backend.orchestrator.pipeline import run_pipeline
from backend.orchestrator.state import PipelineState


def run(raws: list[RawOffer], **profile: object) -> PipelineState:
    return asyncio.run(run_pipeline("qa", UserProfile(**profile), raws, {}))  # type: ignore[arg-type]


def form(oid: str, **kw: object) -> RawOffer:
    return RawOffer(offer_id=oid, source="form", form=ManualOfferForm(**kw))  # type: ignore[arg-type]


def text(oid: str, body: str) -> RawOffer:
    return RawOffer(offer_id=oid, source="text", text=body)


DENVER = form("B", company="Beta", job_title="Data Analyst", office_city="Denver", office_state="CO", base_salary=70000)


def test_1_messy_photo_is_read_with_offline_ocr():
    p = SAMPLES_DIR / "offers" / "s3_B_piedmont-ridge.png"
    st = run(
        [
            RawOffer(offer_id="A", source="file", file_name=p.name, media_type="image/png", content=p.read_bytes()),
            DENVER,
        ]
    )
    a = st.parsed_offers["A"]
    assert a.text_source == "ocr" and a.fields_found >= 8 and a.location.matched
    assert st.decision is not None and not st.degraded


def test_2_no_salary_stated_is_flagged_not_guessed():
    st = run(
        [
            text(
                "A",
                "We're pleased to offer you the Analyst role at Acme in our Denver, CO office. Start date: June 1, 2026.",
            ),
            DENVER,
        ]
    )
    a = st.parsed_offers["A"]
    assert a.fields.base_salary.status == "not_stated"
    assert any("Base salary not found" in w for w in a.warnings)
    pay = next(r for r in st.paychecks.results if r.offer_id == "A")
    assert not pay.computed
    row = next(r for r in st.decision.scorecard if r.offer_id == "A")
    assert "salary" in row.missing and row.left_over_monthly is None


def test_3_unsupported_city_gets_no_budget_but_the_run_finishes():
    st = run([form("A", job_title="Analyst", office_city="Anchorage", office_state="AK", base_salary=80000), DENVER])
    a = st.parsed_offers["A"]
    assert not a.location.matched and any("isn't in TrueOffer's 52-metro dataset" in w for w in a.warnings)
    assert not next(b for b in st.city_budgets.budgets if b.offer_id == "A").computed
    assert next(r for r in st.paychecks.results if r.offer_id == "A").state_tax == 0  # Alaska: no wage tax
    assert st.decision is not None and st.decision.winner == "B"


def test_4_fully_remote_offer_uses_where_you_would_live():
    remote = text(
        "A",
        "We're excited to offer you the Data Analyst role at Brightwave. This is a fully remote position. "
        "Base salary: $75,000 per year. Start date: June 1, 2026.",
    )
    st = run(
        [remote, form("B", job_title="Data Analyst", office_city="Chicago", office_state="IL", base_salary=75000)],
        remote_city="Denver, CO",
    )
    loc = st.parsed_offers["A"].location
    assert loc.basis == "remote_residence" and loc.metro_name.startswith("Denver")
    assert next(r for r in st.paychecks.results if r.offer_id == "A").state_tax > 0  # Colorado tax, not none


def test_5_no_income_tax_state_vs_city_income_tax():
    st = run(
        [
            form("A", job_title="Analyst", office_city="Austin", office_state="TX", base_salary=70000),
            form("B", job_title="Analyst", office_city="Pittsburgh", office_state="PA", base_salary=70000),
        ]
    )
    tx, pa = (next(r for r in st.paychecks.results if r.offer_id == k) for k in ("A", "B"))
    assert tx.state_tax == 0 and tx.local_tax == 0
    assert pa.state_tax > 0 and pa.local_tax > 0 and pa.take_home_monthly < tx.take_home_monthly


def test_6_identical_offers_are_a_tie():
    same = {
        "company": "Same Co",
        "job_title": "Analyst",
        "office_city": "Denver",
        "office_state": "CO",
        "base_salary": 70000,
    }
    st = run([form("A", **same), form("B", **same)])
    assert st.decision.is_tie and st.decision.monthly_advantage == 0
    assert "close" in st.decision.headline.lower()


def test_7_non_offer_document_is_flagged():
    st = run(
        [
            text("A", "Grocery list: apples, bread, milk, eggs, coffee, rice, beans and cheese. Pick up dry cleaning."),
            DENVER,
        ]
    )
    a = st.parsed_offers["A"]
    assert not a.is_offer_letter and any("doesn't look like a job offer" in w for w in a.warnings)


@pytest.mark.parametrize(
    "payload",
    [
        {"offers": []},
        {
            "offers": [
                {"offer_id": "A", "source": "text", "text": ""},
                {"offer_id": "B", "source": "text", "text": "  "},
            ]
        },
        {"offers": [{"offer_id": "A", "source": "file"}, {"offer_id": "B", "source": "form"}]},
    ],
)
def test_8_empty_submission_is_rejected_with_a_clear_message(payload):
    with TestClient(app) as c:
        r = c.post("/api/compare", files={"payload": (None, json.dumps(payload))})
    assert r.status_code == 422 and r.json()["detail"]


def test_9_three_offers_are_ranked():
    st = run(
        [
            form("A", job_title="Analyst", office_city="Tucson", office_state="AZ", base_salary=62000),
            form("B", job_title="Analyst", office_city="Pittsburgh", office_state="PA", base_salary=68000),
            form("C", job_title="Analyst", office_city="Raleigh", office_state="NC", base_salary=70000),
        ]
    )
    assert sorted(r.rank for r in st.decision.scorecard) == [1, 2, 3]
    assert set(st.negotiation.recruiter_questions) == {"A", "B", "C"}


def test_10_hourly_wage_is_annualized_once_by_the_parser():
    st = run(
        [
            text(
                "A",
                "We are pleased to offer you the position of Lab Technician at Hollis Labs in our Denver, CO "
                "office. Pay: $24.50 per hour, 40 hours per week. Start date: June 1, 2026.",
            ),
            DENVER,
        ]
    )
    f = st.parsed_offers["A"].fields
    assert f.pay_basis == "hourly" and f.base_salary.status == "derived"
    assert f.base_salary.value == pytest.approx(24.5 * 40 * 52)
    assert next(r for r in st.paychecks.results if r.offer_id == "A").gross_salary == pytest.approx(24.5 * 40 * 52)
