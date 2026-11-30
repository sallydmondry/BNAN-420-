# TrueOffer: project context

BNAN 420 final project. TrueOffer is a web-based multi-agent product that helps college seniors and new grads compare 2–3 job offers in different cities. It shows what each offer is **really** worth after taxes, rent, cost of living, benefits and lifestyle. The core message: **the bigger salary isn't always the better offer.**

## Operating mode: works with NO external API

- The product must run end to end **with no API keys and no network calls at request time**.
- Decision (2026-11-19): the user does NOT want to use a Claude API key. Ship and demo in local mode (`LLM_MODE=off` in `.env.example`, `render.yaml`). The optional Claude path in `core/llm.py` stays but is never required.
- `LLM_MODE=auto` (default): if `ANTHROPIC_API_KEY` is set, agents use Claude for language tasks (extraction, explanations, the email). Otherwise each agent uses its **local engine**:
  - a rules/regex extractor
  - offline OCR (RapidOCR/ONNX)
  - data-driven text generation from computed facts
- `LLM_MODE=off` forces local mode, and every LLM call has a local fallback.
- Every agent reports which engine it used (`engine: "claude" | "local"`).
- Public data is downloaded **once at build time** by `backend/data/download_data.py`, then split into per-agent tables by `backend/data/build_agent_tables.py`. Processed files are committed under `backend/data/processed/` (they are small). Runtime never fetches data, and each processed table is read by exactly one agent's loader (`manifest.json` records the owner).

## Architecture

```
Browser (React/Vite/TS/Tailwind) ──POST /api/compare──► FastAPI ──► Orchestrator (no business logic)
     ▲                                                     │
     └──────────── SSE /api/compare/{id}/events ◄──────────┤ progress events + final result
                                                           ▼
 Stage 1 · Read each offer      [1] Offer Parser (one per offer, parallel)         → parsed_offers
 Stage 2 · Analyze in parallel  [2] Paycheck [3] Cost of Living [4] Market [5] Lifestyle
                                → paychecks · city_budgets · market_benchmarks · lifestyle_scores
 Stage 3 · Decide               [6] Decision Strategist                            → decision
 Stage 4 · Negotiate            [7] Negotiation Coach                              → negotiation
```

- `backend/orchestrator/`: `pipeline.py` (stages, timeouts, degraded mode, `recalculate()`), `views.py` (frozen view
  per agent from `CONTRACT.reads`), `merge.py` (single-writer; `OwnershipError`), `registry.py` (agents, owners,
  contracts JSON, distinctness matrix), `state.py` (`PipelineState`, one owner per field), `run_store.py`.
- Failed/timed-out agents set `state.degraded=True`; later stages use what's available.
- What-ifs (`/api/recalculate`) re-run agents 2, 3 and 6 deterministically (no LLM). Sensitivity uses alternatives
  priced by Paycheck (0/15% 401(k), 0/150% bonus) and Cost of Living (other housing); the Strategist scales rent.

### Agents (`backend/agents/<agent>/`: agent.py, models.py, tools.py, prompt.md, __main__.py, tests/)

| # | Package | Mission | Exclusive loader(s) | Owns |
|---|---|---|---|---|
| 1 | `offer_parser` | Extracts structured offer terms from each offer document. | `offer_geography` | `parsed_offers` |
| 2 | `paycheck` | Calculates take-home pay after federal, FICA, state and local taxes and pre-tax 401(k). | `tax_tables` | `paychecks` |
| 3 | `cost_of_living` | Prices a realistic monthly budget for each city given the user's housing choice. | `housing_prices` | `city_budgets` |
| 4 | `market` | Benchmarks each salary against BLS wage data and summarizes company review signals. | `wages`, `reviews` | `market_benchmarks` |
| 5 | `lifestyle` | Scores each city against the user's lifestyle priorities. | `lifestyle` | `lifestyle_scores` |
| 6 | `decision_strategist` | Combines every agent's output into a weighted scorecard, a recommendation, and a sensitivity analysis. | none | `decision` |
| 7 | `negotiation_coach` | Writes the negotiation email and recruiter questions for the user's chosen offer. | none | `negotiation` |

Every agent subclasses `BaseAgent` (`core/agent_base.py`): `CONTRACT`, a frozen `ReadOnlyView` input, one output
model (declares its `state_field`), `execute()`, `explain()` (LLM + dollar guard), and runs alone with
`python -m backend.agents.<agent> --fixture fixtures/<agent>_sample.json`. Full contracts: `docs/AGENT_CONTRACTS.md`
(regenerate with `python -m scripts.gen_agent_contracts` after editing a CONTRACT; a test fails if it's stale).

**Distinctness rules (R1–R7), enforced by `backend/tests/test_architecture.py`:** one-verb mission; each loader in
`backend/data/loaders/` imported by exactly one agent; every state field has one owner; agents see only `reads`; no
agent imports another (or the orchestrator/api); `core`/`orchestrator`/`api` import no loaders or agent tools; every
prompt has Mission / You receive / You return / You must NOT; handoffs are logged (field names only) and shown in
Under the hood. When adding a feature, put the logic in the one agent that owns that knowledge.

## Conventions

- Python 3.11+, full type hints, docstrings on every public function, pydantic v2.
- Handoff models (anything passed between agents) live **only** in `backend/core/models.py`. Each agent's input
  view lives in `backend/agents/<agent>/models.py`; its prompt in `backend/agents/<agent>/prompt.md`.
- Agents never import each other, never touch `PipelineState`, and get only the fields in `CONTRACT.reads`.
- **Never hardcoded or fake outputs.** Every number is computed from user input plus real data. Simulated data (reviews, sample offers) is clearly labeled `SIMULATED`.
- **All money math is deterministic Python, never LLM arithmetic.** LLMs only extract fields or explain numbers they are given. Generated text is checked so it introduces no new dollar figures (`core/guards.py`).
- **Every number shows its source and assumption** (`source`, `data_year` and `formula` fields on budget lines, tax lines and lifestyle inputs).
- All outputs are ESTIMATES for comparison, not tax, legal or financial advice. Taxes assume a single filer, the standard deduction, no other income and residence in the office city.
- Frontend: brand tokens only in `frontend/src/lib/tokens.ts` (imported by `tailwind.config.ts`; never write hex in components). The only hues allowed are the brand palette plus the cool-gray neutrals (no green/yellow/orange/purple). Offer series colors: A=Arizona Blue #0C234B, B=Arizona Red #AB0520, C=Arroyo Blue #106AB1. Status is always icon + label + color.

## Privacy rules (enforced in code)

- Uploaded offer files and text are processed **in memory only**. They are never written to disk, never logged and never stored. File bytes are `exclude=True` in models.
- Logs (`core/logging.py`) record only run id, agent, status and timing, never offer contents or salaries. Use `log_event()`; do not `print()` user data.
- The run store is in-memory with a 30-minute TTL. `/api/recalculate` is stateless: the browser sends back the structured context.

## Commands

```bash
# backend (from repo root)
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # runtime + ruff/mypy
.venv/bin/python -m backend.data.download_data      # rebuild processed data (needs network, one time)
.venv/bin/python -m backend.data.build_agent_tables  # re-split per-agent tables from processed/_build (offline)
.venv/bin/uvicorn backend.main:app --reload --port 8000
./scripts/check.sh                                   # everything: lint, types, tests, matrix, docs, contrast, eval, build
.venv/bin/python -m pytest                          # all tests (pytest.ini: testpaths=backend)
.venv/bin/python -m scripts.distinctness_report      # agents × data/fields matrix, fails on any shared cell
.venv/bin/python -m scripts.gen_agent_contracts      # regenerate docs/AGENT_CONTRACTS.md after editing a CONTRACT
.venv/bin/python -m backend.agents.paycheck --fixture fixtures/paycheck_sample.json   # run one agent alone
.venv/bin/python -m backend.tests.run_pipeline_eval  # full pipeline on all 6 samples

# frontend
cd frontend && npm install && npm run dev            # Vite on :5173, proxies /api to :8000
npm run build                                         # output served by FastAPI from frontend/dist
npm run lint && npm run format:check                  # ESLint + Prettier
```

- Local Node lives at `~/.local/node/bin` (portable install). Add it to PATH before running npm.
- Git: the user manages GitHub themselves. Do not add remotes, push, or use `gh`.

## Data (see backend/data/SOURCES.md)

- REAL:
  - IRS Rev. Proc. 2025-32 (TY2026 brackets and standard deduction)
  - IRS Pub 15 (Social Security wage base)
  - Tax Foundation 2026 state brackets
  - curated local income taxes with official source URLs
  - BEA RPP (metro)
  - Zillow ZORI
  - BLS OEWS May 2025 (metro)
  - BLS Consumer Expenditure Survey
  - Census ACS 2024 1-year
  - Census Gazetteer
  - NOAA 1991–2020 Normals
- SIMULATED: `data/simulated/reviews.json` (fictional companies) and `data/samples/*` (fictional offer letters plus ground truth).

## Phase status

Track progress here. Update this section at the end of each phase. (Phases 0–7 below describe the original build and use
its pre-refactor file names; the refactor section after them is current.)

- [x] Phase 0 scaffold & models
- [x] Phase 1 data layer — all sources built, incl. BLS OEWS May 2025 metro (oews.parquet, 33,304 rows, all 52 metros; national file oesm25nat.zip not added, so benchmarks are metro-only). Rent uses ACS B25031 × ZORI (HUD FMR dropped: huduser.gov blocks automated clients). Samples + simulated reviews built.
- [x] Phase 2 agents — all 6 agents + core/finance.py, core/scoring.py, core/guards.py, core/llm.py, services/rules_extractor.py, services/text_extract.py, prompts/*.md. Rules extractor: 195/195 sample fields correct; take-home matches the independent worksheet to the cent on all 13 offers.
- [x] Phase 3 orchestrator & API — services/orchestrator.py (3 stages, timeouts, degraded mode), services/run_store.py (in-memory, 30-min TTL), api/routes.py (compare, SSE events, result, recalculate, samples, metros, sources, health), main.py (serves frontend/dist, security headers).
- [x] Phase 4 frontend — React/Vite/TS/Tailwind: input (upload/paste/form, profile, priorities, 6 samples), live agent progress, results (headline, paycheck chart, offer cards, scorecard, what-if sliders via /api/recalculate, sensitivity, per-offer detail tabs with sources, negotiation email, recruiter questions, under-the-hood, sources). Deep link `/?sample=<id>`.
- [x] Phase 5 QA — `pytest backend/tests` = 54 passing (finance, extractor incl. unseen letters, scoring/guards, API, privacy of logs/responses, degraded mode); `run_pipeline_eval` = 195/195 fields, 0 take-home mismatches. UI checked by headless Chrome screenshots at desktop and 500 px.
- [x] Phase 6 deployment — Dockerfile (multi-stage, OCR models preloaded at build), render.yaml (free tier, LLM_MODE=off), run.sh + "Start TrueOffer.command" one-click local launch. Docker image NOT build-tested locally (Docker not installed on this Mac).
- [x] Phase 7 docs — README.md, docs/ARCHITECTURE.md, docs/DEMO_SCRIPT.md (was DEMO_GUIDE.md), docs/screenshots/.
- [x] Post-launch fix (2026-11-19): a user's PDF letter lost job title + city. Rewrote parse_title/parse_location (labels, many sentence forms, role-noun validation, signature guard, city w/o state for supported metros), added PDFium spacing fallback, and an "Add or correct details" override in the UI (form sent with file/text sources). Tests: 102 passing (backend/tests/test_phrasings.py = 22 phrasings × text/PDF).
- [ ] Remaining (user): create GitHub repo + push; optionally deploy on Render from GitHub; course write-up / slides / demo video.

## Refactor: distinct agents (started 2026-11-30, branch `refactor/distinct-agents`)

Goal: 7 provably distinct agents (Offer Parser, Paycheck, Cost of Living, Market, Lifestyle, Decision Strategist,
Negotiation Coach) in 4 stages, enforced by tests, plus a UI cleanup. Rules R1–R7 (one mission; exclusive data;
single-writer state; read-only input views; no cross-imports; prompt with a "You must NOT" list; visible handoffs).
See `docs/agent_audit.md` (audit + proposed map) and `docs/ui_audit.md`.

- Git: Xcode Command Line Tools are NOT installed, so `/usr/bin/git` doesn't work. The repo was created and is
  committed with **dulwich** (pure-Python git) from a scratch venv: `pip install dulwich`, then `dulwich add .`,
  `dulwich commit -m ...`. Local commits only: never add remotes or push. Pre-refactor tarball:
  `~/TrueOffer_backups/TrueOffer_pre_refactor_2026-11-30.tgz`.
- Baseline: `eval/baseline.json` (from `python -m scripts.eval_snapshot --out eval/baseline.json`). Every phase must
  run `python -m scripts.eval_snapshot --compare eval/baseline.json` and explain any difference.
- Screenshots: Playwright (scratch venv) driving system Chrome (`channel="chrome"`). Plain `chrome --headless
  --window-size=375,...` does not give a true 375 px viewport.

Refactor phase status:
- [x] Phase 0: branch, baseline, agent audit, UI audit, proposed map. User approved the recommendations (2026-11-30):
  drop Lifestyle "cost of fun"; Paycheck Agent owns total comp; recruiter questions stay for every offer.
- [x] Phase 1: framework. `core/agent_base.py` (BaseAgent, ReadOnlyView, cli_main), `core/contracts.py`,
  `orchestrator/` (state, registry, views, merge, pipeline, run_store), agents in `backend/agents/<agent>/`
  (agent.py, models.py, tools.py, prompt.md, __main__.py, tests/). `core/finance.py` + `core/scoring.py` removed
  (logic now in paycheck/cost_of_living/decision_strategist tools). Negotiation Coach split done early (no behavior
  change). Sensitivity uses scenarios priced by Paycheck (0/15% 401k, 0/150% bonus) and Cost of Living (other
  housing). Eval identical to baseline (`eval/phase1.json`). 107 tests.
- [x] Phase 2: one loader per agent in `backend/data/loaders/` (offer_geography, tax_tables, housing_prices, wages,
  reviews, lifestyle); `data/lookups.py` removed; per-agent tables built by `backend/data/build_agent_tables.py`
  (intermediates in `processed/_build/`, never loaded at runtime); `core/geo_text.py` = state names/aliases (text only);
  parser no longer reads reviews (letterhead + "Co." rules); Lifestyle "cost of fun" removed; Market notes factual,
  advice moved to Negotiation Coach `talking_points`; all 7 prompt.md rewritten with Mission / You receive / You
  return / You must NOT. Eval: see `eval/CHANGES.md`. 112 tests.
- [x] Phase 3: `backend/tests/test_architecture.py` (86 checks: ast import graph, loader ownership incl. manifest
  table owners, reads == view model paths, single owner per state field, merge rejects foreign writes, frozen views,
  handoffs follow contracts, prompts have 4 sections, each agent runs alone from `fixtures/<agent>_sample.json`).
  `scripts/distinctness_report.py` -> `docs/distinctness_matrix.md` (0 shared cells), `scripts/gen_agent_contracts.py`
  -> `docs/AGENT_CONTRACTS.md` (test fails if stale), `scripts/make_fixtures.py`. Verified by injecting violations.
- [x] Phase 4: frontend rebuilt as `src/components/ui/` (primitives) + `src/features/{input,pipeline,results,under-the-hood}` +
  `src/lib/` (api, types, tokens, glossary, format, useAgents). Colors only in `src/lib/tokens.ts` (Tailwind palette
  replaced). Results IA: verdict → scorecard → breakdown tabs (each names its agent) → what-if (+ sensitivity) →
  negotiate (copy/DOCX/PDF via `/api/export/email.*`) → under the hood (contracts, handoffs, matrix, sources).
  Pipeline cards from `/api/agents`. AA contrast: `scripts/contrast_check.py`. Audit resolutions in docs/ui_audit.md.
- [x] Phase 5: `./scripts/check.sh` (or `make check`; `make` itself needs Xcode CLT, so use the script on this Mac)
  runs ruff lint+format, mypy (0 issues, pydantic plugin; `pyproject.toml`), pytest, distinctness report, contracts doc
  check, contrast check, eval vs `eval/approved.json`, ESLint (no `any`, no `!`, no hex outside tokens), Prettier,
  tsc strict + build. Dev tools in `requirements-dev.txt` / frontend devDependencies. 10 QA edge cases in
  `backend/tests/test_edge_cases.py`.
- [x] Phase 6: README, docs/ARCHITECTURE.md, architecture.html (+ docs/TrueOffer_Architecture.pdf, 1 page), docs/DEMO_SCRIPT.md
  (15-s Under the hood beat), screenshots refreshed. Deploy check: Docker is NOT installed here; verified by staging the
  image's file set (.dockerignore now excludes processed/_build, fixtures, docs, eval), `npm ci` + build from the
  lockfile, and running the API from the staged copy (all 7 agents finish). Run `docker build .` before redeploying.
