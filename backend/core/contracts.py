"""Agent contracts: the machine-readable definition of what makes each agent distinct.

Every agent module declares one ``CONTRACT``. The orchestrator builds each agent's read-only input view from
``reads`` only, refuses outputs for fields not in ``writes``, and the architecture tests check ``data_loaders``,
``reads`` and ``writes`` against the code. ``docs/AGENT_CONTRACTS.md`` is generated from these objects.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AgentContract:
    """One agent's job description, enforced by code and tests.

    Attributes:
        key: Stable id used in state ownership, events and logs (e.g. ``"paycheck"``).
        name: Display name (e.g. ``"Paycheck Agent"``).
        number: Position in the pipeline (1-7).
        stage: Orchestrator stage (1 parse, 2 analyze in parallel, 3 decide, 4 negotiate).
        mission: One sentence, one main verb.
        reads: Dotted ``PipelineState`` paths the agent may see (e.g. ``"parsed_offers.location.cbsa"``).
        writes: ``PipelineState`` fields the agent alone owns.
        data_sources: Human-readable names of the datasets only this agent loads.
        data_loaders: Python modules (``backend.data.loaders.*``) only this agent imports.
        uses_llm_for: The single judgment the LLM helps with (or how it explains), if any.
        owns_decision: The real decision this agent makes, even with no LLM.
        must_not: Jobs that belong to other agents.
    """

    key: str
    name: str
    number: int
    stage: int
    mission: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    data_sources: tuple[str, ...]
    data_loaders: tuple[str, ...]
    uses_llm_for: str
    owns_decision: str
    must_not: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """JSON-friendly dict (tuples become lists)."""
        return {k: list(v) if isinstance(v, tuple) else v for k, v in asdict(self).items()}
