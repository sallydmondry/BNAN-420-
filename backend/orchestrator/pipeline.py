"""Orchestrator: runs the seven agents in four stages over a shared ``PipelineState``.

Stage 1 (parallel, one per offer):  Offer Parser
Stage 2 (parallel):                 Paycheck · Cost of Living · Market · Lifestyle
Stage 3:                            Decision Strategist
Stage 4:                            Negotiation Coach

The orchestrator contains no business logic. It only schedules agents, builds each one's read-only view from its
contract, records the handoff, merges the output into the field the agent owns, handles timeouts and partial
failure, and emits progress events (status and timing only — never offer data).
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from typing import Any, Optional

from backend.core.agent_base import BaseAgent
from backend.core.config import get_settings
from backend.core.logging import log_event, log_handoff
from backend.core.models import (
    AgentStatus,
    Handoff,
    ProgressEvent,
    RawOffer,
    RecalcContext,
    RecalcResponse,
    UserProfile,
)
from backend.orchestrator import registry
from backend.orchestrator.merge import merge
from backend.orchestrator.registry import (
    COST_OF_LIVING,
    DECISION_STRATEGIST,
    LIFESTYLE,
    MARKET,
    NEGOTIATION_COACH,
    OFFER_PARSER,
    PAYCHECK,
)
from backend.orchestrator.state import PipelineState
from backend.orchestrator.views import build_view

Emit = Callable[[ProgressEvent], None]


def _no_emit(_e: ProgressEvent) -> None:
    return None


def _record_handoffs(state: PipelineState, agent: BaseAgent[Any, Any], offer_id: Optional[str]) -> None:
    """Note which owner's fields flowed into this agent's view (field names only)."""
    own = registry.owners()
    by_src: dict[str, list[str]] = {}
    for path in agent.contract.reads:
        by_src.setdefault(own.get(path.split(".")[0], "?"), []).append(path)
    for src, fields in by_src.items():
        state.handoffs.append(
            Handoff(
                from_agent=src,
                to_agent=agent.contract.key,
                offer_id=offer_id,
                fields=fields,
            )
        )
        log_handoff(state.run_id, src, agent.contract.key, fields)


async def run_agent(
    state: PipelineState,
    agent: BaseAgent[Any, Any],
    emit: Emit = _no_emit,
    offer_id: Optional[str] = None,
    allow_llm: bool = True,
) -> bool:
    """Run one agent on its view with a timeout, merge its output, and report status. Returns success."""
    c = agent.contract
    key = f"{c.key}:{offer_id}" if offer_id else c.key
    view = build_view(state, agent, offer_id)
    _record_handoffs(state, agent, offer_id)
    st = AgentStatus(agent=c.key, state="running", started_at=time.time(), summary=c.mission)
    state.status[key] = st
    emit(
        ProgressEvent(
            type="agent_started",
            run_id=state.run_id,
            agent=c.key,
            offer_id=offer_id,
            stage=c.stage,
            summary=c.mission,
        )
    )
    log_event(state.run_id, key, "started")
    t0 = time.perf_counter()
    err: Optional[str] = None
    try:
        out = await asyncio.wait_for(agent.run(view, allow_llm=allow_llm), timeout=get_settings().agent_timeout_seconds)
    except TimeoutError:
        err = "timed out"
    except Exception as e:
        err = type(e).__name__
    ms = int((time.perf_counter() - t0) * 1000)
    st.elapsed_ms = ms
    if err:
        st.state, st.error = "failed", err
        state.degraded = True
        if c.key not in state.degraded_agents:
            state.degraded_agents.append(c.key)
        emit(
            ProgressEvent(
                type="agent_failed",
                run_id=state.run_id,
                agent=c.key,
                offer_id=offer_id,
                stage=c.stage,
                elapsed_ms=ms,
                summary=f"{c.name} didn't finish ({err})",
            )
        )
        log_event(state.run_id, key, "timeout" if err == "timed out" else "failed", ms, code=err)
        return False
    merge(state, c, out)
    st.state, st.summary = "done", out.summary or "done"
    emit(
        ProgressEvent(
            type="agent_finished",
            run_id=state.run_id,
            agent=c.key,
            offer_id=offer_id,
            stage=c.stage,
            elapsed_ms=ms,
            summary=st.summary,
            data={"engine": out.engine, "confidence": out.confidence},
        )
    )
    log_event(state.run_id, key, "finished", ms)
    return True


async def run_pipeline(
    run_id: str, profile: UserProfile, raw_offers: list[RawOffer], pasted_reviews: dict[str, str], emit: Emit = _no_emit
) -> PipelineState:
    """Execute all four stages and return the populated state."""
    t_start = time.perf_counter()
    state = PipelineState(
        run_id=run_id,
        user_profile=profile,
        offer_ids=[o.offer_id for o in raw_offers],
        raw_offers={o.offer_id: o for o in raw_offers},
        pasted_reviews=dict(pasted_reviews),
        llm_mode="claude" if get_settings().claude_enabled else "local",
    )
    emit(
        ProgressEvent(
            type="pipeline_started",
            run_id=run_id,
            summary=f"Comparing {len(raw_offers)} offers",
            data={"offers": state.offer_ids, "llm_mode": state.llm_mode},
        )
    )

    # Stage 1: one Offer Parser per offer, in parallel
    await asyncio.gather(*[run_agent(state, OFFER_PARSER, emit, offer_id=o.offer_id) for o in raw_offers])
    for o in raw_offers:  # privacy: drop file bytes / text as soon as parsing is over
        o.content = None
        o.text = None
    state.raw_offers = {}
    if not state.parsed_offers:
        state.errors.append("None of the offers could be read.")
        state.total_elapsed_ms = int((time.perf_counter() - t_start) * 1000)
        return state

    # Stage 2: four independent agents in parallel
    await asyncio.gather(*[run_agent(state, a, emit) for a in (PAYCHECK, COST_OF_LIVING, MARKET, LIFESTYLE)])
    state.pasted_reviews = {}
    state.recalc_context = RecalcContext(
        user_profile=state.user_profile,
        parsed_offers=state.parsed_offers,
        market_benchmarks=state.market_benchmarks,
        lifestyle_scores=state.lifestyle_scores,
    )
    # Stage 3: decide
    await run_agent(state, DECISION_STRATEGIST, emit)
    # Stage 4: negotiate (only when there is a decision to act on)
    if state.decision is not None:
        await run_agent(state, NEGOTIATION_COACH, emit)
    state.total_elapsed_ms = int((time.perf_counter() - t_start) * 1000)
    return state


def apply_overrides(profile: UserProfile, overrides: Optional[dict[str, Any]]) -> UserProfile:
    """Return a validated copy of ``profile`` with ``overrides`` merged in (nested dicts merge too)."""
    if not overrides:
        return profile
    data = profile.model_dump()
    for k, v in overrides.items():
        if isinstance(v, dict) and isinstance(data.get(k), dict):
            data[k] = {**data[k], **v}
        else:
            data[k] = v
    return UserProfile.model_validate(data)


async def recalculate(ctx: RecalcContext, overrides: Optional[dict[str, Any]] = None) -> RecalcResponse:
    """What-if: re-run the Paycheck, Cost of Living and Decision Strategist agents with changed assumptions.

    Deterministic (``allow_llm=False``), stateless, and through the same views and merge as a full run.
    """
    profile = apply_overrides(ctx.user_profile, overrides)
    state = PipelineState(
        run_id="recalc",
        user_profile=profile,
        offer_ids=list(ctx.parsed_offers),
        parsed_offers=ctx.parsed_offers,
        market_benchmarks=ctx.market_benchmarks,
        lifestyle_scores=ctx.lifestyle_scores,
    )
    await asyncio.gather(run_agent(state, PAYCHECK, allow_llm=False), run_agent(state, COST_OF_LIVING, allow_llm=False))
    await run_agent(state, DECISION_STRATEGIST, allow_llm=False)
    return RecalcResponse(decision=state.decision, paychecks=state.paychecks, city_budgets=state.city_budgets)
