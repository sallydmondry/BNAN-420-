"""Architecture tests: the agents are distinct because the code says so, not because the docs do.

R1 one mission · R2 exclusive knowledge · R3 owned output · R4 limited input · R5 no cross-imports ·
R6 distinct reasoning (prompts) · R7 visible handoffs. Imports are read with ``ast``, never by running the code.
"""

from __future__ import annotations

import ast
import asyncio
import json
import re
import subprocess
import sys
import typing
from pathlib import Path
from typing import Any, Optional

import pytest
from pydantic import BaseModel, ValidationError

from backend.core.agent_base import ReadOnlyView
from backend.core.config import BACKEND, PROCESSED_DIR, ROOT
from backend.core.errors import OwnershipError
from backend.core.models import CityBudgetReport, PaycheckReport, UserProfile
from backend.orchestrator import registry
from backend.orchestrator.merge import merge
from backend.orchestrator.pipeline import run_pipeline
from backend.orchestrator.state import NON_AGENT_OWNERS, PipelineState
from backend.orchestrator.views import build_view
from backend.tests.run_pipeline_eval import load_samples, sample_inputs

AGENTS_DIR = BACKEND / "agents"
LOADERS_DIR = BACKEND / "data" / "loaders"
AGENT_KEYS = [a.contract.key for a in registry.AGENTS]
LOADER_MODULES = sorted(f"backend.data.loaders.{p.stem}" for p in LOADERS_DIR.glob("*.py") if p.stem != "__init__")
CONTRACT = {a.contract.key: a.contract for a in registry.AGENTS}


def imports_of(path: Path) -> set[str]:
    """Every module a file imports (``from a.b import c`` yields ``a.b`` and ``a.b.c``)."""
    out: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            out.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module)
            out.update(f"{node.module}.{a.name}" for a in node.names)
    return out


def code_files(root: Path, include_tests: bool = False) -> list[Path]:
    """Python files under ``root`` (tests excluded unless asked)."""
    return [p for p in root.rglob("*.py") if include_tests or "tests" not in p.relative_to(root).parts]


def agent_imports(key: str, include_tests: bool = False) -> set[str]:
    """All imports made by one agent package."""
    return set().union(*(imports_of(p) for p in code_files(AGENTS_DIR / key, include_tests)))


def loaders_in(imports: set[str]) -> set[str]:
    """The data loader modules among ``imports``."""
    return {m for m in LOADER_MODULES if m in imports}


# --------------------------------------------------------------------------- R5: no cross-imports


def test_every_agent_package_is_registered():
    pkgs = sorted(p.name for p in AGENTS_DIR.iterdir() if (p / "agent.py").exists())
    assert pkgs == sorted(AGENT_KEYS)


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_no_agent_imports_another_agent(key):
    bad = {
        m
        for m in agent_imports(key, include_tests=True)
        if m.startswith("backend.agents.") and not m.startswith(f"backend.agents.{key}")
    }
    assert not bad, f"{key} imports another agent: {sorted(bad)}"


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_agents_never_import_the_orchestrator_or_api(key):
    bad = {m for m in agent_imports(key) if m.startswith(("backend.orchestrator", "backend.api", "backend.main"))}
    assert not bad, bad


# --------------------------------------------------------------------------- R2: exclusive knowledge


def test_each_data_loader_is_imported_by_exactly_one_agent():
    users: dict[str, set[str]] = {m: set() for m in LOADER_MODULES}
    for key in AGENT_KEYS:
        for m in loaders_in(agent_imports(key)):
            users[m].add(key)
    for p in code_files(BACKEND):  # nothing outside agents may import a loader
        if "agents" in p.relative_to(BACKEND).parts or p.parent == LOADERS_DIR:
            continue
        for m in loaders_in(imports_of(p)):
            users[m].add(str(p.relative_to(BACKEND)))
    bad = {m: sorted(u) for m, u in users.items() if len(u) != 1}
    assert not bad, f"loaders not used by exactly one agent: {bad}"


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_agents_import_exactly_the_loaders_their_contract_declares(key):
    assert loaders_in(agent_imports(key)) == set(CONTRACT[key].data_loaders)


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_agents_read_data_only_through_their_loaders(key):
    """No direct file access: no data-directory constants and no data modules other than loaders."""
    src = "\n".join(p.read_text() for p in code_files(AGENTS_DIR / key))
    assert not re.search(r"\b(PROCESSED_DIR|SIMULATED_DIR|RAW_DIR|SAMPLES_DIR|read_parquet|read_csv)\b", src)
    other_data = {
        m for m in agent_imports(key) if m.startswith("backend.data") and not m.startswith("backend.data.loaders")
    }
    assert not other_data, other_data


def test_each_processed_table_is_opened_by_one_agents_loader():
    """Every runtime table named in a loader belongs (per manifest.json) to the agent that imports that loader."""
    manifest = json.loads((PROCESSED_DIR / "manifest.json").read_text())["tables"]
    owner_of_loader = {m: k for k in AGENT_KEYS for m in CONTRACT[k].data_loaders}
    for mod in LOADER_MODULES:
        src = (LOADERS_DIR / f"{mod.rsplit('.', 1)[-1]}.py").read_text()
        for table, meta in manifest.items():
            if re.search(rf"['\"]{table}(\.parquet|\.json)?['\"]", src):
                assert not meta.get("build_only"), f"{mod} opens build-only table {table}"
                assert meta.get("agent") == owner_of_loader[mod], (mod, table, meta.get("agent"))


@pytest.mark.parametrize("key", ["decision_strategist", "negotiation_coach"])
def test_strategist_and_coach_load_no_data(key):
    assert CONTRACT[key].data_loaders == ()
    assert not {m for m in agent_imports(key) if m.startswith("backend.data")}


@pytest.mark.parametrize("pkg", ["core", "orchestrator", "api"])
def test_core_orchestrator_and_api_contain_no_domain_logic(pkg):
    """They import no data loaders and no agent tools (the orchestrator may import agent *classes* to schedule them)."""
    imps = set().union(*(imports_of(p) for p in code_files(BACKEND / pkg)))
    assert not loaders_in(imps)
    assert not {m for m in imps if re.match(r"backend\.agents\.\w+\.tools", m)}
    if pkg == "core":
        assert not {m for m in imps if m.startswith(("backend.agents", "backend.orchestrator", "backend.data"))}
    if pkg == "api":
        assert not {m for m in imps if m.startswith("backend.agents")}


# --------------------------------------------------------------------------- R3: owned output


def test_every_state_field_has_exactly_one_owner():
    own = registry.owners()
    assert set(own) == set(PipelineState.model_fields)
    writes = [f for a in registry.AGENTS for f in a.contract.writes]
    assert len(writes) == len(set(writes))
    assert not set(writes) & set(NON_AGENT_OWNERS)


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_output_model_fills_only_an_owned_field(key):
    agent = registry.by_key(key)
    assert agent.output_model.state_field in agent.contract.writes


def test_merge_rejects_fields_the_agent_does_not_own():
    state = PipelineState(run_id="t", user_profile=UserProfile())
    with pytest.raises(OwnershipError):  # Paycheck Agent returning a city budget
        merge(state, CONTRACT["paycheck"], CityBudgetReport())
    merge(state, CONTRACT["paycheck"], PaycheckReport())
    with pytest.raises(OwnershipError):  # written twice
        merge(state, CONTRACT["paycheck"], PaycheckReport())


# --------------------------------------------------------------------------- R4: limited input


def _view_paths(model: type[BaseModel], prefix: str = "") -> set[str]:
    """Dotted leaf paths of a view model, descending only into nested ReadOnlyView models."""
    out: set[str] = set()
    hints = typing.get_type_hints(model)
    for name in model.model_fields:
        t = hints[name]
        args = [a for a in typing.get_args(t) if a is not type(None)]
        inner = (
            typing.get_args(t)[1]
            if typing.get_origin(t) is dict
            else (args[0] if typing.get_origin(t) in (typing.Union, Optional) and args else t)
        )
        path = f"{prefix}{name}"
        if isinstance(inner, type) and issubclass(inner, ReadOnlyView):
            out |= _view_paths(inner, path + ".")
        else:
            out.add(path)
    return out


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_declared_reads_match_the_view_model(key):
    agent = registry.by_key(key)
    assert issubclass(agent.view_model, ReadOnlyView)
    assert _view_paths(agent.view_model) == set(agent.contract.reads)


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_reads_only_existing_state_fields(key):
    assert {r.split(".")[0] for r in CONTRACT[key].reads} <= set(PipelineState.model_fields)


def test_only_the_parser_sees_raw_offers_and_only_the_strategist_sees_every_output():
    readers = {k: {r.split(".")[0] for r in CONTRACT[k].reads} for k in AGENT_KEYS}
    assert [k for k, r in readers.items() if "raw_offers" in r] == ["offer_parser"]
    outputs = {"paychecks", "city_budgets", "market_benchmarks", "lifestyle_scores"}
    assert [k for k, r in readers.items() if outputs <= r] == ["decision_strategist"]


@pytest.fixture(scope="module")
def sample_state() -> PipelineState:
    s = next(x for x in load_samples()["samples"] if x["id"] == "tech-aus-sf")
    return asyncio.run(run_pipeline("arch", UserProfile(**s["profile"]), sample_inputs(s), {}))


def test_views_are_frozen_minimal_copies(sample_state):
    view: Any = build_view(sample_state, registry.by_key("paycheck"))
    offer = next(iter(view.parsed_offers.values()))
    assert set(type(offer.fields).model_fields) == {
        r.split(".")[-1] for r in CONTRACT["paycheck"].reads if r.startswith("parsed_offers.fields.")
    }
    assert not hasattr(offer.fields, "company") and not hasattr(offer, "label")
    with pytest.raises(ValidationError):
        view.user_profile = None
    offer.fields.base_salary.value = 1.0  # a leaf copy: mutating it cannot touch the shared state
    assert all(p.fields.base_salary.value != 1.0 for p in sample_state.parsed_offers.values())


# --------------------------------------------------------------------------- R7: visible handoffs


def test_handoffs_follow_the_contracts(sample_state):
    own = registry.owners()
    assert sample_state.handoffs
    for h in sample_state.handoffs:
        assert set(h.fields) <= set(CONTRACT[h.to_agent].reads)
        assert {own[f.split(".")[0]] for f in h.fields} == {h.from_agent}


# --------------------------------------------------------------------------- R1 + R6: mission and reasoning


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_mission_is_one_sentence_with_one_main_verb(key):
    m = CONTRACT[key].mission
    assert m.endswith(".") and m.count(". ") == 0
    assert re.match(r"^[A-Z][a-z]+s\b", m), "starts with one present-tense verb (extracts, calculates, ...)"


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_every_agent_has_a_prompt_with_a_must_not_section(key):
    text = (AGENTS_DIR / key / "prompt.md").read_text()
    for heading in ("## Mission", "## You receive", "## You return", "## You must NOT"):
        assert heading in text, f"{key}/prompt.md is missing '{heading}'"
    must_not = text.split("## You must NOT", 1)[1]
    assert must_not.count("\n- ") >= 3


def test_prompts_are_distinct():
    prompts = [(AGENTS_DIR / k / "prompt.md").read_text() for k in AGENT_KEYS]
    assert len(set(prompts)) == len(prompts)


# --------------------------------------------------------------------------- isolation + generated docs


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_each_agent_runs_alone_from_its_fixture(key):
    fixture = ROOT / "fixtures" / f"{key}_sample.json"
    r = subprocess.run(
        [sys.executable, "-m", f"backend.agents.{key}", "--fixture", str(fixture)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        env={"LLM_MODE": "off", "PATH": ""},
    )
    assert r.returncode == 0, r.stderr[-2000:]
    out = json.loads(r.stdout[r.stdout.index("{") :])
    assert out["agent"] == key and out["summary"]


def test_agent_contracts_doc_is_generated_from_code():
    from scripts.gen_agent_contracts import OUT, render

    assert OUT.read_text() == render(), "run: python -m scripts.gen_agent_contracts"


def test_distinctness_matrix_has_no_shared_cells():
    from scripts.distinctness_report import render

    _, shared = render()
    assert shared == []
