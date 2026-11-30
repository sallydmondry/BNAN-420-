"""Generate docs/AGENT_CONTRACTS.md from the CONTRACT objects in code, so the docs never drift.

.venv/bin/python -m scripts.gen_agent_contracts          # write the file
.venv/bin/python -m scripts.gen_agent_contracts --check  # exit 1 if the file is out of date
"""

from __future__ import annotations

import argparse
import sys

from backend.core.config import ROOT
from backend.orchestrator import registry

OUT = ROOT / "docs" / "AGENT_CONTRACTS.md"


def _list(items: list[str]) -> str:
    return "\n".join(f"- {x}" for x in items) if items else "- (none)"


def render() -> str:
    """The whole document as Markdown."""
    cs = registry.contracts()
    lines = [
        "# Agent contracts",
        "",
        "Generated from the `CONTRACT` object in each `backend/agents/<agent>/agent.py` by "
        "`python -m scripts.gen_agent_contracts`. Do not edit by hand: `backend/tests/test_architecture.py` fails if "
        "this file is out of date.",
        "",
        "| # | Stage | Agent | Mission | Writes (owns) | Hands to |",
        "|---|---|---|---|---|---|",
    ]
    names = {c["key"]: c["name"] for c in cs}
    for c in cs:
        lines.append(
            f"| {c['number']} | {c['stage']} · {registry.STAGES[c['stage']]} | {c['name']} | {c['mission']} | "
            f"`{'`, `'.join(c['writes'])}` | {', '.join(names[k] for k in c['hands_to']) or '—'} |"
        )
    for c in cs:
        lines += [
            "",
            f"## {c['number']}. {c['name']} (`{c['key']}`)",
            "",
            f"**Mission.** {c['mission']}",
            "",
            f"**Stage.** {c['stage']} · {registry.STAGES[c['stage']]}",
            "",
            f"**Owns the decision.** {c['owns_decision']}",
            "",
            f"**Uses the LLM for.** {c['uses_llm_for']}",
            "",
            "**Reads (its read-only view):**",
            _list([f"`{r}`" for r in c["reads"]]),
            "",
            "**Writes (owns):**",
            _list([f"`{w}`" for w in c["writes"]]),
            "",
            "**Exclusive data sources:**",
            _list(c["data_sources"]),
            "",
            "**Data loaders it alone imports:**",
            _list([f"`{m}`" for m in c["data_loaders"]]),
            "",
            "**Must NOT:**",
            _list(c["must_not"]),
            "",
            f"**Receives from:** {', '.join(c['reads_from'])} · **Hands to:** "
            f"{', '.join(names[k] for k in c['hands_to']) or 'the user'}",
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text = render()
    if a.check:
        ok = OUT.exists() and OUT.read_text() == text
        print(
            "AGENT_CONTRACTS.md is "
            + ("up to date" if ok else "OUT OF DATE: run python -m scripts.gen_agent_contracts")
        )
        sys.exit(0 if ok else 1)
    OUT.write_text(text)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
