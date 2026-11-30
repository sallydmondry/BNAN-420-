"""Single-writer merge: only the orchestrator writes agent outputs into the state, and only into owned fields."""

from __future__ import annotations

from typing import Any

from backend.core.contracts import AgentContract
from backend.core.errors import OwnershipError
from backend.core.models import AgentOutput
from backend.orchestrator.registry import owners
from backend.orchestrator.state import PipelineState


def merge(state: PipelineState, contract: AgentContract, output: AgentOutput) -> None:
    """Write ``output`` into the one state field it declares, refusing anything the agent does not own."""
    field = output.state_field
    if field not in contract.writes:
        raise OwnershipError(f"{contract.key} returned '{field}', which is not in its contract's writes")
    if owners().get(field) != contract.key:
        raise OwnershipError(f"'{field}' is owned by {owners().get(field)}, not {contract.key}")
    current: Any = getattr(state, field)
    if isinstance(current, dict):
        key = getattr(output, "offer_id", None)
        if key is None or key in current:
            raise OwnershipError(f"{contract.key} wrote '{field}[{key}]' twice")
        current[key] = output
    elif current is not None:
        raise OwnershipError(f"'{field}' was already written this run")
    else:
        setattr(state, field, output)
