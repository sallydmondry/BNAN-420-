"""Save each agent's exact input view from a real (SIMULATED) sample run, so every agent can run alone.

    .venv/bin/python -m scripts.make_fixtures          # writes fixtures/<agent>_sample.json
    .venv/bin/python -m backend.agents.paycheck --fixture fixtures/paycheck_sample.json

The views are built by the orchestrator's own ``build_view`` from each contract's ``reads`` — the same handoff the
agent receives in a full run. Sample offers are fictional, so the fixtures contain no personal data.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

os.environ.setdefault("LLM_MODE", "off")

from backend.core.config import ROOT, SAMPLES_DIR
from backend.core.models import RawOffer, UserProfile
from backend.orchestrator import registry
from backend.orchestrator.pipeline import run_pipeline
from backend.orchestrator.registry import OFFER_PARSER
from backend.orchestrator.views import build_view

FIXTURES = ROOT / "fixtures"
SAMPLE_ID = "data-3way"
PARSER_SAMPLE_FILE = "s6_C_oak-city.txt"


def _write(name: str, data: object) -> Path:
    FIXTURES.mkdir(exist_ok=True)
    p = FIXTURES / f"{name}_sample.json"
    p.write_text(json.dumps(data, indent=2) + "\n")
    return p


async def main() -> None:
    """Run one sample and save every agent's view."""
    samples = json.loads((SAMPLES_DIR / "samples.json").read_text())["samples"]
    s = next(x for x in samples if x["id"] == SAMPLE_ID)
    raws = [
        RawOffer(
            offer_id=o["offer_id"],
            label=o["label"],
            source="text",
            text=(SAMPLES_DIR / "offers" / o["file"]).read_text(),
        )
        if o["format"] == "txt"
        else RawOffer(
            offer_id=o["offer_id"],
            label=o["label"],
            source="file",
            file_name=o["file"],
            content=(SAMPLES_DIR / "offers" / o["file"]).read_bytes(),
        )
        for o in s["offers"]
    ]
    state = await run_pipeline("fixtures", UserProfile(**s["profile"]), raws, {})

    # Offer Parser: raw text is excluded from every dump by design, so add it back for this one fixture.
    text = (SAMPLES_DIR / "offers" / PARSER_SAMPLE_FILE).read_text()
    pv = OFFER_PARSER.view_for(
        RawOffer(offer_id="C", label="Offer C", source="text", text=text),  # type: ignore[attr-defined]
        state.user_profile.remote_city,
    )
    data = pv.model_dump(mode="json")
    data["raw_offers"]["C"]["text"] = text
    print("wrote", _write("offer_parser", data))
    for agent in registry.AGENTS[1:]:
        view = build_view(state, agent)
        print("wrote", _write(agent.contract.key, view.model_dump(mode="json")))


if __name__ == "__main__":
    asyncio.run(main())
