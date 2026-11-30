"""BaseAgent: the one shape every TrueOffer agent shares. Same shape, different jobs.

* ``contract``      what the agent reads, writes, loads and must not do (``core.contracts``)
* ``view_model``    the frozen, read-only input view the orchestrator builds from ``contract.reads``
* ``output_model``  the single output model it returns (declares the one state field it owns)
* ``run()``         validates the view, times the call, stamps agent id/confidence/elapsed on the output
* ``execute()``     the agent's own job (implemented by each agent)
* ``explain()``     optional LLM wording of numbers the agent already computed, guarded against new dollars

Every agent package also runs on its own from a saved JSON view:
``python -m backend.agents.<agent> --fixture fixtures/<agent>_sample.json``.
"""

from __future__ import annotations

import argparse
import asyncio
import inspect
import time
from abc import ABC, abstractmethod
from collections.abc import Iterable
from functools import cached_property
from pathlib import Path
from typing import ClassVar, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

from backend.core import llm
from backend.core.contracts import AgentContract
from backend.core.errors import ContractError
from backend.core.guards import safe_text
from backend.core.models import AgentOutput


class ReadOnlyView(BaseModel):
    """Base for every agent input view: frozen, and unknown fields are rejected.

    Nested ``ReadOnlyView`` models mirror the dotted paths in ``AgentContract.reads``; any other model type is a
    leaf (copied whole from the state). The architecture tests compare the two.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")


ViewT = TypeVar("ViewT", bound=ReadOnlyView)
OutT = TypeVar("OutT", bound=AgentOutput)


class BaseAgent(ABC, Generic[ViewT, OutT]):
    """Abstract agent. Subclasses set the three class attributes and implement ``execute``."""

    contract: ClassVar[AgentContract]
    view_model: ClassVar[type[ReadOnlyView]]
    output_model: ClassVar[type[AgentOutput]]

    @cached_property
    def prompt(self) -> str:
        """This agent's system prompt (``prompt.md`` next to its ``agent.py``)."""
        return Path(inspect.getfile(type(self))).with_name("prompt.md").read_text(encoding="utf-8")

    async def run(self, view: ViewT, *, allow_llm: bool = True) -> OutT:
        """Run the agent on its view. ``allow_llm=False`` forces the deterministic/local path (what-ifs)."""
        if not isinstance(view, self.view_model):
            raise ContractError(f"{self.contract.key} expected {self.view_model.__name__}, got {type(view).__name__}")
        t0 = time.perf_counter()
        out = await self.execute(view, allow_llm=allow_llm and llm.claude_enabled())
        if not isinstance(out, self.output_model):
            raise ContractError(f"{self.contract.key} must return {self.output_model.__name__}")
        out.agent = self.contract.key
        out.confidence = round(min(1.0, max(0.0, out.confidence)), 2)
        out.elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return out

    @abstractmethod
    async def execute(self, view: ViewT, *, allow_llm: bool) -> OutT:
        """Do this agent's one job. ``allow_llm`` is already False when Claude is disabled."""

    async def explain(
        self, facts: str, fallback: str, allowed: Iterable[float], *, allow_llm: bool, max_tokens: int = 600
    ) -> tuple[str, bool]:
        """Ask Claude (with this agent's prompt) to word ``facts``; keep it only if it adds no new dollar figures.

        Returns ``(text, used_claude)``; ``fallback`` is the local, data-driven template.
        """
        text = await llm.generate(self.prompt, facts, max_tokens=max_tokens) if allow_llm else None
        return safe_text(text, fallback, allowed)


def cli_main(agent: BaseAgent[ViewT, OutT]) -> None:
    """``python -m backend.agents.<agent> --fixture view.json``: run one agent alone and print its output."""
    ap = argparse.ArgumentParser(description=f"Run the {agent.contract.name} alone on a saved input view.")
    ap.add_argument("--fixture", required=True, type=Path, help="JSON file matching the agent's input view")
    ap.add_argument("--llm", action="store_true", help="allow Claude if an API key is configured")
    args = ap.parse_args()
    view = agent.view_model.model_validate_json(args.fixture.read_text())
    out = asyncio.run(agent.run(view, allow_llm=args.llm))  # type: ignore[arg-type]
    print(out.model_dump_json(indent=2))
