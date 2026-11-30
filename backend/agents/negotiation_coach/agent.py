"""Agent 7 — Negotiation Coach: writes the negotiation email and recruiter questions for the user's chosen offer.

It takes the Decision Strategist's choice as given (it never re-ranks), cites only evidence other agents produced
(the Market Agent's wage percentiles, competing offers' base salaries), and asks about what each letter left out.
"""

from __future__ import annotations

import json
from typing import Optional

from backend.agents.negotiation_coach import tools
from backend.agents.negotiation_coach.models import NegotiationView
from backend.core.agent_base import BaseAgent
from backend.core.contracts import AgentContract
from backend.core.guards import collect_numbers
from backend.core.models import Negotiation, NegotiationEmail
from backend.core.money import usd_abs

CONTRACT = AgentContract(
    key="negotiation_coach",
    name="Negotiation Coach",
    number=7,
    stage=4,
    mission="Writes the negotiation email and recruiter questions for the user's chosen offer.",
    reads=("decision", "market_benchmarks", "parsed_offers.label", "parsed_offers.fields"),
    writes=("negotiation",),
    data_sources=("Negotiation playbook (which asks fit which gaps in an offer); no datasets",),
    data_loaders=(),
    uses_llm_for="Polishing the email's wording (it may not add any number that isn't in the evidence).",
    owns_decision="What to ask for (base, signing bonus, relocation) and which questions each recruiter should answer.",
    must_not=(
        "Change the recommendation or re-rank offers",
        "Invent market data or numbers",
        "Calculate taxes, rent or scores",
    ),
)


def draft_email(view: NegotiationView, offer_id: Optional[str]) -> NegotiationEmail:
    """Polite, specific email to one offer's recruiter using only evidence other agents computed."""
    d = view.decision
    if offer_id is None or d is None or offer_id not in view.parsed_offers:
        return NegotiationEmail()
    rows = d.scorecard
    top = next((r for r in rows if r.offer_id == offer_id), None)
    if top is None:
        return NegotiationEmail()
    mr = next(
        (r for r in (view.market_benchmarks.results if view.market_benchmarks else []) if r.offer_id == offer_id), None
    )
    f = view.parsed_offers[offer_id].fields
    m = usd_abs
    evidence: list[str] = []
    body_mid = ""
    below_median = False
    if mr and mr.salary_percentile is not None and mr.wages.p50 and top.base_salary:
        evidence.append(
            f"BLS OEWS May 2025: {mr.soc_title} in {mr.wages.area_name} — 25th percentile "
            f"{m(mr.wages.p25 or 0)}, median {m(mr.wages.p50)}; this offer ≈ {mr.salary_percentile:.0f}th "
            "percentile."
        )
        if mr.salary_percentile < 50:
            occ = f"the closest matching occupation ({mr.soc_title})" if mr.soc_title else "this role"
            bench = (
                f"below the 25th percentile of {m(mr.wages.p25)}"
                if mr.salary_percentile < 25 and mr.wages.p25
                else f"below the local median of {m(mr.wages.p50)}"
            )
            body_mid = (
                f"I looked at Bureau of Labor Statistics wage data for {occ} in {mr.wages.area_name}: a base "
                f"salary of {m(top.base_salary)} is {bench}. "
            )
            below_median = True
    others = [
        r
        for r in rows
        if r.offer_id != offer_id and r.base_salary and top.base_salary and r.base_salary > top.base_salary
    ]
    if others:
        o = max(others, key=lambda r: r.base_salary or 0)
        evidence.append(f"Competing offer: {o.label} base {m(o.base_salary or 0)}.")
        body_mid += f"I also have another offer with a base salary of {m(o.base_salary or 0)}. "
    asks = tools.package_asks(f, below_median)
    ask_txt = asks[0] if len(asks) == 1 else ", ".join(asks[:-1]) + f" or {asks[-1]}"
    title = top.job_title if top.job_title != "Title not stated" else "the role"
    company = top.company if top.company != "Company not stated" else "your team"
    body = (
        f"Hi,\n\nThank you again for the offer to join {company} as {title}. I'm excited about the role and the "
        f"team, and I'd love to make this work.\n\n{body_mid}Would there be any flexibility on {ask_txt}?\n\n"
        "I'm hoping to make a decision soon and appreciate you considering this. Happy to talk by phone if that's "
        "easier.\n\nBest regards,\n[Your name]"
    )
    return NegotiationEmail(
        offer_id=offer_id,
        subject=f"Question about my {title} offer",
        body=body,
        evidence=evidence,
    )


class NegotiationCoachAgent(BaseAgent[NegotiationView, Negotiation]):
    """Agent 7."""

    contract = CONTRACT
    view_model = NegotiationView
    output_model = Negotiation

    async def execute(self, view: NegotiationView, *, allow_llm: bool) -> Negotiation:
        """Draft the email for the chosen offer (the Strategist's winner) and questions for every recruiter."""
        chosen = view.decision.winner if view.decision else None
        email = draft_email(view, chosen)
        engine = "local"
        if email.body and view.decision is not None:
            rows = view.decision.scorecard
            top = next(r for r in rows if r.offer_id == chosen)
            allowed = (
                collect_numbers(top)
                + collect_numbers(view.market_benchmarks)
                + collect_numbers([r.base_salary for r in rows])
            )
            facts = json.dumps({"draft": email.body, "evidence": email.evidence})
            email.body, used = await self.explain(facts, email.body, allowed, allow_llm=allow_llm, max_tokens=700)
            engine = "claude" if used else engine
        questions = {oid: tools.missing_term_questions(p.fields) for oid, p in view.parsed_offers.items()}
        bench = next(
            (r for r in (view.market_benchmarks.results if view.market_benchmarks else []) if r.offer_id == chosen),
            None,
        )
        points = tools.talking_points(bench.salary_percentile if bench else None) if chosen else []
        log = [
            f"Drafted the email for Offer {chosen}, the Decision Strategist's choice."
            if chosen
            else "No offer was chosen, so no email was drafted.",
            f"Used {len(email.evidence)} piece(s) of evidence from the Market Agent and the scorecard.",
            "Wrote recruiter questions for each offer from the terms its letter did not state.",
        ]
        conf = 0.9 if email.body else 0.5
        summary = (
            f"Email for Offer {chosen} · {sum(len(q) for q in questions.values())} questions"
            if chosen
            else "Recruiter questions only"
        )
        return Negotiation(
            email=email,
            talking_points=points,
            recruiter_questions=questions,
            log=log,
            confidence=conf,
            engine=engine,
            summary=summary,
        )


AGENT = NegotiationCoachAgent()
