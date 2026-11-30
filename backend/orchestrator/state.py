"""PipelineState: the shared, typed state handed from stage to stage.

Every field has exactly one owner. Agent-owned fields are claimed by ``AgentContract.writes`` (checked by
``registry.owners()``); the rest are listed here as owned by the user (inputs) or the orchestrator (bookkeeping).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional

from pydantic import BaseModel, Field

from backend.core.models import (
    AgentStatus,
    CityBudgetReport,
    Decision,
    Handoff,
    LifestyleReport,
    MarketReport,
    Negotiation,
    OfferId,
    ParsedOffer,
    PaycheckReport,
    RawOffer,
    RecalcContext,
    UserProfile,
)

USER = "user"
ORCHESTRATOR = "orchestrator"

NON_AGENT_OWNERS: dict[str, str] = {
    "user_profile": USER,
    "raw_offers": USER,
    "pasted_reviews": USER,
    "run_id": ORCHESTRATOR,
    "created_at": ORCHESTRATOR,
    "llm_mode": ORCHESTRATOR,
    "offer_ids": ORCHESTRATOR,
    "status": ORCHESTRATOR,
    "handoffs": ORCHESTRATOR,
    "degraded": ORCHESTRATOR,
    "degraded_agents": ORCHESTRATOR,
    "errors": ORCHESTRATOR,
    "recalc_context": ORCHESTRATOR,
    "total_elapsed_ms": ORCHESTRATOR,
}


class PipelineState(BaseModel):
    """Shared state. Agents never touch it: they get read-only views and return outputs the orchestrator merges."""

    run_id: str
    created_at: float = Field(default_factory=lambda: datetime.now(UTC).timestamp())
    llm_mode: str = "local"
    offer_ids: list[OfferId] = Field(default_factory=list)
    # user inputs (PRIVACY: raw offers and pasted reviews are never serialized)
    user_profile: UserProfile
    raw_offers: dict[str, RawOffer] = Field(default_factory=dict, exclude=True, repr=False)
    pasted_reviews: dict[str, str] = Field(default_factory=dict, exclude=True, repr=False)
    # agent-owned outputs (one owner each; see each agent's CONTRACT.writes)
    parsed_offers: dict[str, ParsedOffer] = Field(default_factory=dict)
    paychecks: Optional[PaycheckReport] = None
    city_budgets: Optional[CityBudgetReport] = None
    market_benchmarks: Optional[MarketReport] = None
    lifestyle_scores: Optional[LifestyleReport] = None
    decision: Optional[Decision] = None
    negotiation: Optional[Negotiation] = None
    # orchestrator bookkeeping
    status: dict[str, AgentStatus] = Field(default_factory=dict)
    handoffs: list[Handoff] = Field(default_factory=list)
    degraded: bool = False
    degraded_agents: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    recalc_context: Optional[RecalcContext] = None
    total_elapsed_ms: int = 0
