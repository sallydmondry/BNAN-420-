# TrueOffer architecture

Seven agents, four stages, one orchestrator with no business logic. The agent contracts are in
[AGENT_CONTRACTS.md](AGENT_CONTRACTS.md) (generated from code) and the ownership grid is in
[distinctness_matrix.md](distinctness_matrix.md).

## Design principles

1. **Distinct agents, enforced by tests.** Each agent has one mission, exclusive data, one owned output, a limited
   read-only input, no imports of other agents, its own prompt with a "You must NOT" list, and visible handoffs.
   `backend/tests/test_architecture.py` checks every rule against the code.
2. **No external API needed.** Every language task has a local engine: a rules extractor, offline OCR
   (RapidOCR/ONNX) and template text built from computed facts. Claude is an optional upgrade (`core/llm.py`) that
   returns `None` whenever it's disabled, fails or declines; every caller treats `None` as "use local."
3. **All money math is deterministic Python**, inside the agent that owns it. Generated text goes through
   `core/guards.py`, which rejects any dollar figure the engine didn't produce.
4. **Every number carries its source.** Tax lines, budget lines and lifestyle dimensions include `formula`,
   `source` and `data_year`, and the UI shows them all.
5. **Data is built once, never fetched at runtime.** `data/download_data.py` builds shared intermediates
   (`processed/_build/`, never loaded at runtime); `data/build_agent_tables.py` splits them so each processed
   table belongs to exactly one agent (recorded in `manifest.json`).
6. **Privacy.** Upload bytes, letter text and pasted reviews are `exclude=True` in the models, dropped right after
   they are used, never written to disk and never logged. Logs carry run id, agent, status, timing and handoff
   *field names* only.

## The framework

| Piece | File | What it does |
|---|---|---|
| `AgentContract` | `core/contracts.py` | key, name, number, stage, mission, `reads`, `writes`, data sources, data loaders, LLM use, decision owned, must-not list |
| `BaseAgent` | `core/agent_base.py` | `contract`, `view_model`, `output_model`; `run()` validates the view, times the call and stamps the output; `execute()` is each agent's job; `explain()` wraps the LLM with the dollar guard; `cli_main()` runs an agent alone from a JSON fixture |
| `ReadOnlyView` | `core/agent_base.py` | frozen pydantic base for every agent's input; nested views mirror the dotted `reads` paths |
| Handoff models | `core/models.py` | the typed outputs that travel between agents; each declares its `state_field` |
| `PipelineState` | `orchestrator/state.py` | shared state; every field has exactly one owner (agent, user input, or orchestrator bookkeeping) |
| `build_view` | `orchestrator/views.py` | projects the state onto an agent's `reads` (deep copies; one offer at a time for the parser) |
| `merge` | `orchestrator/merge.py` | writes an output into the one field it owns; raises `OwnershipError` otherwise |
| Registry | `orchestrator/registry.py` | the seven agents, the owner map, contracts JSON and the distinctness matrix |

## Request flow

```
POST /api/compare (multipart: payload JSON + file_A/B/C)
  └─ api/routes.py validates (2–3 offers, ≤10 MB each, rate limit, concurrency cap)
       └─ RunRecord in orchestrator/run_store.py (in memory, 30-min TTL)
       └─ background task: orchestrator.pipeline.run_pipeline(...)
            Stage 1  Offer Parser × N (parallel)                           → parsed_offers
            Stage 2  Paycheck · Cost of Living · Market · Lifestyle (parallel)
                     → paychecks · city_budgets · market_benchmarks · lifestyle_scores
            Stage 3  Decision Strategist                                   → decision
            Stage 4  Negotiation Coach                                     → negotiation
          each step: build_view → record handoff → run with timeout → merge → ProgressEvent
GET  /api/compare/{id}/events   SSE: replays + streams ProgressEvents, then `event: result`
POST /api/recalculate           what-if: re-runs Paycheck, Cost of Living, Decision Strategist (no LLM)
GET  /api/agents                contracts + stages + distinctness matrix (drives the pipeline and Under the hood UI)
POST /api/export/email.{docx,pdf}  formats the edited email; nothing stored
```

If an agent fails or times out, the orchestrator marks the run `degraded`, records the agent, and later stages work
with what's available (for example, no market column if the Market Agent fails). The UI flags the partial result.

## How the hard cases stay inside one agent

- **Sensitivity without recomputing taxes or rent.** The Paycheck Agent also prices take-home and total comp at 0%
  and 15% 401(k) and 0% and 150% bonus payout; the Cost of Living Agent also prices the other housing choice. The
  Strategist re-scores with those, and stress-tests rent by scaling the rent it was handed.
- **What-ifs** re-run the deterministic core of agents 2, 3 and 6 through the same views and merge as a full run.
- **Geography.** The parser needs "which metro is this city in" (registry + a precomputed place→metro crosswalk,
  no coordinates); Lifestyle needs "how far is home" (coordinates). Both come from the Census Gazetteer, split at
  build time so each agent loads only its slice. `core/geo_text.py` holds only state names and city nicknames.
- **Money left over** is synthesis, so only the Strategist computes it: take-home − (rent + living costs + loans +
  other), with loans and other fixed costs passed through as Cost of Living budget lines.

## Agents

1. **Offer Parser** (`agents/offer_parser/`). `text_extract.py` identifies the file from its bytes and reads PDF
   text (pdfplumber), scans and photos (pypdfium2 + RapidOCR), DOCX or plain text. `extractor.py` segments the text
   and classifies each dollar amount by its nearest compensation keyword; dedicated patterns handle 401(k) formulas,
   bonus %, PTO, start date, arrangement, company (letterhead, sentence patterns), title and location. Missing
   fields stay "not stated in offer." Hourly pay is annualized once, here.
2. **Paycheck Agent** (`agents/paycheck/`). 2026 federal brackets and standard deduction, Social Security (6.2% to
   $184,500), Medicare (+0.9% over $200k), Tax Foundation state brackets with state rules, curated city taxes; 401(k)
   (capped) and Section 125 premiums before tax. Total comp over 1 and 3 years. Scenario re-pricing for sensitivity.
3. **Cost of Living Agent** (`agents/cost_of_living/`). Rent = ZORI × ACS bedroom median ÷ ACS all-units median (a
   1-bedroom alone; an (n+1)-bedroom split n+1 ways with n roommates). Living costs = BLS CE one-person spending ×
   BEA price parity for the category. Loans and other fixed costs as lines. The other housing choice, for sensitivity.
4. **Market Agent** (`agents/market/`). Title → SOC via ordered keyword rules (Claude optional for unusual titles);
   salary percentile interpolated between OEWS 10/25/50/75/90 and clamped 1–99; factual position notes; culture from
   SIMULATED or pasted reviews.
5. **Lifestyle Agent** (`agents/lifestyle/`). Percentile rank among the 52 metros for national parks nearby, share of
   residents 22–34 and population, comfortable-weather days, and commute; distance to family scores 100 within 50
   miles and 0 at 2,000. Weighted by the user's 0–5 priorities. No money data at all.
6. **Decision Strategist** (`agents/decision_strategist/`). Money left over (100 for the best, −10 points per
   $100/month behind), total comp (proportional), lifestyle, market position, culture; weighted by the user's
   weights; a top-two gap under 2 points is a tie; the sensitivity checks above.
7. **Negotiation Coach** (`agents/negotiation_coach/`). For the Strategist's choice: talking points from the
   offer's wage percentile, an email citing only Market Agent evidence and competing base salaries, and questions
   for every recruiter about what each letter didn't state.

## Frontend

React 18 + Vite + TypeScript (strict) + Tailwind + Recharts. `src/components/ui/` holds primitives only;
`src/features/` holds input, pipeline, results and under-the-hood; `src/lib/` holds the API client, types, glossary,
formatting and `tokens.ts`, the only place colors live. Tailwind's palette is replaced by the brand palette plus
cool grays, so off-brand colors can't be written, and ESLint rejects hex values outside `tokens.ts`. The pipeline
screen and Under the hood read the contracts from `/api/agents`, so the UI always shows what the code enforces.
`/?sample=<id>` deep-links to a sample comparison.

## Security

- Upload limits: 10 MB per file, 10 PDF pages, file type checked from its bytes.
- Per-IP rate limit, a cap on concurrent runs, and a timeout on every agent.
- Strict CSP (nothing loads from third-party origins; the Inter font is bundled), `X-Frame-Options: DENY`,
  `nosniff`, `no-referrer`.
- The sample-file endpoint serves only files listed in `samples.json`, so path traversal is blocked.
- Letter text is data, never instructions: the optional Claude prompt says so, and Claude-extracted values are
  accepted only if their quote appears verbatim in the letter.
