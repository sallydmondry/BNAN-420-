"""The seven agents, their contracts, field ownership, and the distinctness matrix (metadata only)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from backend.agents.cost_of_living.agent import AGENT as COST_OF_LIVING
from backend.agents.decision_strategist.agent import AGENT as DECISION_STRATEGIST
from backend.agents.lifestyle.agent import AGENT as LIFESTYLE
from backend.agents.market.agent import AGENT as MARKET
from backend.agents.negotiation_coach.agent import AGENT as NEGOTIATION_COACH
from backend.agents.offer_parser.agent import AGENT as OFFER_PARSER
from backend.agents.paycheck.agent import AGENT as PAYCHECK
from backend.core.agent_base import BaseAgent
from backend.core.errors import OwnershipError
from backend.orchestrator.state import NON_AGENT_OWNERS, PipelineState

AGENTS: tuple[BaseAgent[Any, Any], ...] = (
    OFFER_PARSER,
    PAYCHECK,
    COST_OF_LIVING,
    MARKET,
    LIFESTYLE,
    DECISION_STRATEGIST,
    NEGOTIATION_COACH,
)
STAGES: dict[int, str] = {1: "Read each offer", 2: "Analyze in parallel", 3: "Decide", 4: "Negotiate"}


@lru_cache(maxsize=1)
def owners() -> dict[str, str]:
    """State field -> its single owner. Raises ``OwnershipError`` on any double claim or unknown field."""
    out = dict(NON_AGENT_OWNERS)
    for a in AGENTS:
        for f in a.contract.writes:
            if f not in PipelineState.model_fields:
                raise OwnershipError(f"{a.contract.key} claims unknown state field '{f}'")
            if f in out:
                raise OwnershipError(f"'{f}' is claimed by both {out[f]} and {a.contract.key}")
            out[f] = a.contract.key
    missing = set(PipelineState.model_fields) - set(out)
    if missing:
        raise OwnershipError(f"State fields with no owner: {sorted(missing)}")
    return out


def supported_metros() -> list[dict[str, Any]]:
    """Metros the Offer Parser can resolve (asked of the agent; the API never touches its data)."""
    return OFFER_PARSER.supported_metros()


def warm_up() -> None:
    """Ask agents with slow one-time setup (the Offer Parser's OCR models) to do it now."""
    OFFER_PARSER.warm_up()


def by_key(key: str) -> BaseAgent[Any, Any]:
    """Look up an agent by its contract key."""
    return next(a for a in AGENTS if a.contract.key == key)


def contracts() -> list[dict[str, Any]]:
    """Every contract as JSON, in pipeline order, with who it hands its output to."""
    own = owners()
    out = []
    for a in AGENTS:
        c = a.contract.to_dict()
        c["reads_from"] = sorted({own.get(r.split(".")[0], "?") for r in a.contract.reads})
        c["hands_to"] = [
            b.contract.key for b in AGENTS if any(own.get(r.split(".")[0]) == a.contract.key for r in b.contract.reads)
        ]
        out.append(c)
    return out


def distinctness_matrix() -> dict[str, Any]:
    """Agents × data sources and agents × owned state fields, plus any cell shared by two agents."""
    sources: dict[str, list[str]] = {}
    fields: dict[str, list[str]] = {}
    for a in AGENTS:
        for s in a.contract.data_sources:
            sources.setdefault(s, []).append(a.contract.key)
        for f in a.contract.writes:
            fields.setdefault(f, []).append(a.contract.key)
    shared = [{"kind": "data_source", "item": k, "agents": v} for k, v in sources.items() if len(v) > 1] + [
        {"kind": "state_field", "item": k, "agents": v} for k, v in fields.items() if len(v) > 1
    ]
    return {
        "agents": [a.contract.key for a in AGENTS],
        "names": {a.contract.key: a.contract.name for a in AGENTS},
        "data_sources": sources,
        "state_fields": fields,
        "shared": shared,
    }
