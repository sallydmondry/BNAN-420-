"""Build each agent's frozen input view from its contract's ``reads`` list, and nothing else."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel

from backend.core.agent_base import BaseAgent, ReadOnlyView


def _copy(value: Any) -> Any:
    """Leaf values are deep-copied so an agent can never mutate the shared state through its view."""
    if isinstance(value, BaseModel):
        return value.model_copy(deep=True)
    if isinstance(value, (list, tuple)):
        return [_copy(v) for v in value]
    if isinstance(value, dict):
        return {k: _copy(v) for k, v in value.items()}
    return value


def _project(src: Any, paths: list[list[str]], only: Optional[str]) -> Any:
    """Project ``src`` onto the dotted ``paths``. Dicts keyed by offer id are fanned out (and filtered by ``only``)."""
    if isinstance(src, dict) and not any(not p for p in paths):
        return {k: _project(v, paths, only) for k, v in src.items() if only is None or k == only}
    if any(not p for p in paths):
        if isinstance(src, dict) and only is not None:
            src = {k: v for k, v in src.items() if k == only}
        return _copy(src)
    if src is None:
        return None
    groups: dict[str, list[list[str]]] = {}
    for p in paths:
        groups.setdefault(p[0], []).append(p[1:])
    return {name: _project(getattr(src, name), sub, only) for name, sub in groups.items()}


def build_view(state: BaseModel, agent: BaseAgent[Any, Any], offer_id: Optional[str] = None) -> ReadOnlyView:
    """The agent's read-only view: exactly the state paths in ``agent.contract.reads`` (optionally one offer)."""
    tree = _project(state, [r.split(".") for r in agent.contract.reads], offer_id)
    return agent.view_model.model_validate(tree)
