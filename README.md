# TrueOffer

**The bigger salary isn't always the better offer.**

TrueOffer is a web-based, multi-agent AI product that helps college seniors and new grads compare 2–3 job offers in
different cities. Upload the offer letters (PDF, phone photo, Word or pasted text). Seven specialized agents, each
with one job, its own data and a contract the code enforces, work out how much money each offer really leaves you
every month after taxes, rent and living costs, and how it fits the life you want. Every number shows its formula
and its public data source.

> **BNAN 420 · Project B: Build an Agentic AI Product** · Vibe coded with Claude Code · Runs with no API key and no
> paid services · Estimates for comparison, not tax, legal or financial advice.

| Deliverable | Where |
|---|---|
| 1. Working product | Live link: see [Deploying](#deploying) · or run locally with one double-click: [Run it locally](#run-it-locally) |
| 2. Architecture document (one page) | [docs/TrueOffer_Architecture.pdf](docs/TrueOffer_Architecture.pdf) (source: [architecture.html](architecture.html)) |
| 3. Demo video (2–3 min) | Script: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) |
| 4. Source code + README | This repository |

| Home | Results | On a phone |
|---|---|---|
| ![Home page](docs/screenshots/home.png) | ![Results for a 3-offer comparison](docs/screenshots/results-3way.png) | ![Results on a phone](docs/screenshots/mobile.png) |

---

## Contents

- [The problem](#the-problem)
- [Features](#features)
- [Multi-agent design](#multi-agent-design)
- [Why these are separate agents](#why-these-are-separate-agents)
- [Architecture](#architecture)
- [How each agent works](#how-each-agent-works)
- [Data sources](#data-sources)
- [Evaluation vs. ground truth](#evaluation-vs-ground-truth)
- [Privacy and responsible AI](#privacy-and-responsible-ai)
- [Run it locally](#run-it-locally)
- [Deploying](#deploying)
- [Tech stack](#tech-stack)
- [Limitations](#limitations)
- [Project structure](#project-structure)
- [Project history](#project-history)

---

## The problem

New grads usually compare offers by base salary. But a $95,000 offer in New York and an $87,000 offer in Charlotte
are not $8,000 apart once you account for:

- **Taxes:** state income tax ranges from 0% to over 9%, and some cities (NYC, Pittsburgh, Denver) add their own.
- **Rent:** the same apartment can cost twice as much in one metro as in another.
- **Everyday prices:** groceries, transportation, utilities and fun all vary by city.
- **Benefits:** 401(k) matches, signing bonuses, HSA money, equity and PTO differ, and letters describe them inconsistently.
- **Lifestyle:** weather, commute, outdoors, nightlife and distance from family.

TrueOffer turns those factors into one comparable number, **money left over each month**, and a weighted scorecard
based on what *you* care about. In that sample, Charlotte leaves about **$1,800 more per month**, while New York leaves
you **$182 short** each month.

## Features

- **Upload anything:** PDF offer letters, scanned images or phone photos (read with offline OCR), Word files, pasted
  emails, or a manual form. Compare 2 or 3 offers at once. If a letter is unclear, type a correction (city, title,
  salary…) under "Add or correct details" and it is used instead.
- **Seven specialized agents and an orchestrator:** one job, one data source and one owned output each; four agents
  run in parallel; live progress is streamed to the browser.
- **Real public data:** IRS 2026 tax rules, Tax Foundation state brackets, Zillow and Census rents, BLS spending and
  wages, BEA price levels and NOAA climate normals.
- **Money left over each month:** take-home pay minus rent, living costs, student loans and other fixed costs.
- **Weighted scorecard:** money, total compensation (1-year and 3-year), lifestyle fit, market position and culture,
  weighted by your priorities.
- **What-if sliders:** change housing, rent, bonus payout, 401(k), loans, raises or weights and see instant results.
- **What would flip the decision:** the app re-runs the math under different assumptions and tells you which ones
  change the winner.
- **Evidence for every number:** each extracted field shows its quote from the letter, or "not stated in offer."
  Every tax and budget line shows its formula and source.
- **Negotiation help:** a draft email to the recruiter built from BLS wage evidence, plus questions to ask about what
  each letter left out.
- **Under the hood:** each agent's engine, confidence, timing and step log.
- **Private by design:** offers are processed in memory only and never saved or logged.

## Multi-agent design

TrueOffer follows the course framework: each agent has one focused job, and the output of one is the input of the
next.

| Question | TrueOffer |
|---|---|
| 1. Starting raw material? | 2–3 job offer letters (PDF, photo, Word, text) plus the student's profile and priorities |
| 2. What happens before a human sees it? | Extract the terms, calculate take-home pay, price the city, benchmark the pay, score lifestyle fit |
| 3. Where does it end up? | A results page: the winner, money left over each month, a scorecard, what-ifs, a negotiation email |
| 4. Distinct steps? | Seven agents in four stages (below) |
| 5. Where does a human stay in the loop? | The student reviews every extracted term (with its quote), fills in what's "not stated," changes assumptions with the what-if sliders, and edits and sends the email themselves. Nothing is sent automatically. |

| # | Stage | Agent | Mission (one sentence) | Exclusive data | Owns (writes) |
|---|---|---|---|---|---|
| 1 | 1 | **Offer Parser** | Extracts structured offer terms from each offer document. | Offer letters, offline OCR, metro registry + place→metro crosswalk | `parsed_offers` |
| 2 | 2 | **Paycheck Agent** | Calculates take-home pay after federal, FICA, state, and local taxes and pre-tax 401(k). | IRS, Tax Foundation, city tax tables, KFF premium | `paychecks` |
| 3 | 2 | **Cost of Living Agent** | Prices a realistic monthly budget for each city given the user's housing choice. | Zillow ZORI, Census ACS rents, BLS CE, BEA RPP | `city_budgets` |
| 4 | 2 | **Market Agent** | Benchmarks each salary against BLS wage data and summarizes company review signals. | BLS OEWS, SIMULATED reviews | `market_benchmarks` |
| 5 | 2 | **Lifestyle Agent** | Scores each city against the user's lifestyle priorities. | NOAA normals, Census ACS age/commute, NPS parks, place coordinates | `lifestyle_scores` |
| 6 | 3 | **Decision Strategist** | Combines every agent's output into a weighted scorecard, a recommendation, and a sensitivity analysis. | Scoring weights and formula only | `decision` |
| 7 | 4 | **Negotiation Coach** | Writes the negotiation email and recruiter questions for the user's chosen offer. | Negotiation playbook only | `negotiation` |

Each agent's full contract (what it reads, writes, loads, uses the LLM for, and must NOT do) is generated from the
code into **[docs/AGENT_CONTRACTS.md](docs/AGENT_CONTRACTS.md)**. The agents × data and agents × state grid is
**[docs/distinctness_matrix.md](docs/distinctness_matrix.md)** (0 shared cells).

## Architecture

```
Browser (React) ── POST /api/compare ──► FastAPI ──► Orchestrator (schedules, builds views, merges; no business logic)
     ▲                                                  │
     └──── Server-Sent Events: progress + result ◄──────┤
                                                        ▼
 Stage 1 · Read each offer      [1] Offer Parser (one per offer, in parallel)          → parsed_offers
 Stage 2 · Analyze in parallel  [2] Paycheck  [3] Cost of Living  [4] Market  [5] Lifestyle
                                → paychecks · city_budgets · market_benchmarks · lifestyle_scores
 Stage 3 · Decide               [6] Decision Strategist                                → decision
 Stage 4 · Negotiate            [7] Negotiation Coach                                  → negotiation
```

The one-page architecture document is **[architecture.html](architecture.html)** (PDF export:
[docs/TrueOffer_Architecture.pdf](docs/TrueOffer_Architecture.pdf)). Deeper notes: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

**How distinctness is enforced (not just documented):**

- **Contracts in code.** Each `backend/agents/<agent>/agent.py` declares a `CONTRACT` (mission, reads, writes, data
  sources, data loaders, LLM use, must-not list). Every agent subclasses `BaseAgent` (`backend/core/agent_base.py`).
- **Read-only views.** The orchestrator builds each agent's input from its contract's `reads` list only, as a frozen
  pydantic model of deep copies. The Paycheck Agent never sees the company name; only the Offer Parser sees raw text.
- **Single-writer state.** Every `PipelineState` field has exactly one owner. The merge step raises if an agent
  returns a field it doesn't own or writes one twice.
- **Exclusive data.** Each loader in `backend/data/loaders/` is imported by exactly one agent's `tools.py`, and each
  processed table records its one owner in `manifest.json`.
- **Architecture tests** (`backend/tests/test_architecture.py`) check all of this by parsing imports with `ast`, and
  fail the build on any overlap. Each agent also runs alone from a saved input view:
  `python -m backend.agents.paycheck --fixture fixtures/paycheck_sample.json`.
- **Visible handoffs.** Every handoff (which fields flowed from which owner to which agent) is logged by field name
  only and shown in the "Under the hood" view.
- **Deterministic money math.** What-ifs (`/api/recalculate`) re-run the Paycheck, Cost of Living and Decision
  Strategist agents with no LLM. Generated text is rejected if it adds any dollar figure (`backend/core/guards.py`).

## How each agent works

**1. Offer Parser.** Reads each document (pdfplumber, offline RapidOCR for scans and photos, python-docx, or plain
text), extracts 20 terms with a quote for each, and marks anything missing **"not stated in offer"**. It annualizes
hourly pay and matches the office (or your remote home base) to one of 52 metros. *Must NOT* calculate taxes, judge
the salary, or compare offers.

**2. Paycheck Agent.** Applies 2026 federal brackets and the standard deduction, Social Security and Medicare, Tax
Foundation 2026 state brackets with state rules, and city income taxes (NYC, Pittsburgh, Denver and others), after
pre-tax 401(k) and health premiums. It also values the whole package over 1 and 3 years, and re-prices take-home at
0% and 15% 401(k) and 0% and 150% bonus so the Strategist can stress-test without a tax table. *Must NOT* look up
rent, judge market fairness, or rank offers.

**3. Cost of Living Agent.** Rent is Zillow's latest typical rent scaled to the right unit size with Census ACS rents
by bedroom count (your share if you have roommates). Everyday costs are BLS Consumer Expenditure spending scaled by BEA
price parities. It adds your loans and fixed costs as lines, and also prices the other housing choice. *Must NOT*
calculate taxes or compute money left over.

**4. Market Agent.** Maps the job title to a BLS occupation and interpolates the salary's percentile in BLS OEWS
May 2025 wages for the metro. Culture comes from SIMULATED reviews of the fictional sample companies, or from reviews
you paste. *Must NOT* calculate taxes, look up rent, recommend an offer, or give negotiation advice.

**5. Lifestyle Agent.** Ranks each city among the 52 metros on national parks nearby, share of young adults,
comfortable-weather days and commute time, plus distance to your home city, weighted by your 0–5 priorities.
*Must NOT* touch any money numbers.

**6. Decision Strategist.** Computes money left over (take-home − budget), scores five components 0–100, weights
them by your priorities, calls a tie under 2 points, and reports which alternatives (housing, rent, bonus, 401(k),
weights) would flip the winner. *Must NOT* load any dataset or recompute a tax, rent, wage or lifestyle number.

**7. Negotiation Coach.** Takes the Strategist's choice as given and drafts a polite email citing only the Market
Agent's wage percentile and competing base salaries, plus talking points and questions for every recruiter based on
what each letter left out. *Must NOT* change the recommendation or invent market data.

## Why these are separate agents

Each agent owns a different kind of knowledge and a different decision. Merging any two would mean one component
loading two unrelated datasets or answering two unrelated questions:

- **Reading** a letter (Parser) is a language task over untrusted text; **pricing** a paycheck (Paycheck) is tax law.
- **Taxes** follow where you work; **rent and prices** follow where you live and how. Different data, different owners.
- **The market** answers "is this pay fair for this job here?"; **lifestyle** answers "will I like living here?" Neither
  touches the other's data.
- **Deciding** (Strategist) only combines finished outputs with your weights; it has no data of its own, so it can't
  quietly recompute someone else's number.
- **Persuading** (Coach) is a different job from **ranking**: it takes the decision as fixed and writes for a recruiter.

The architecture tests prove the boundaries hold: no agent imports another, and no data source or state field has
two owners.

## Data sources

All public data is downloaded **once** by `backend/data/download_data.py` and committed as small processed files in
`backend/data/processed/`. The app never fetches data while running. Full provenance is in
[backend/data/SOURCES.md](backend/data/SOURCES.md).

| Data | Used for | Year |
|---|---|---|
| IRS Rev. Proc. 2025-32; IRS Publication 15 | Federal brackets, standard deduction, Social Security wage base | TY2026 |
| Tax Foundation state income tax brackets | State income tax | 2026 |
| Official city tax sources (NYC DTF, Pittsburgh, Denver …) | City income taxes | 2026 |
| Zillow Observed Rent Index (ZORI) | Current market rent | latest month |
| Census ACS 1-year (B25031, B25064, B08013, B08303, B01001) | Rent by bedrooms, commute, age mix | 2024 |
| BLS Consumer Expenditure Survey | Living-cost baseline | 2025 |
| BEA Regional Price Parities | Local price levels | 2024 |
| BLS Occupational Employment & Wage Statistics | Salary percentiles by job and metro | May 2025 |
| NOAA U.S. Climate Normals | Weather | 1991–2020 |
| Census Gazetteer + population estimates | Locations, distances, metro list | 2024 |
| National parks list (NPS, via Wikipedia) | Outdoors access | 2025 |
| **SIMULATED:** employee reviews, sample offer letters | Culture signals; demo data | fictional |

## Evaluation vs. ground truth

```bash
./scripts/check.sh                                       # lint, types, 212 tests, matrix, docs, contrast, eval, build
.venv/bin/python -m scripts.eval_snapshot --compare eval/baseline.json   # vs. the pre-refactor baseline
```

| Check | Result |
|---|---|
| Field extraction on 13 sample letters (5 PDF, 1 scanned photo, 7 text) | **195 / 195 fields correct** (with no company list) |
| Take-home pay vs. an independent hand-typed tax worksheet (`backend/tests/ground_truth_worksheet.py`) | **Exact to the cent on all 13 offers**, including NYC and Pittsburgh city taxes |
| 22 real-world ways letters state the job title and city, each as text **and** as a PDF | **44 / 44** |
| The 10 QA edge cases (messy photo, no salary, unsupported city, remote, no-tax state vs. city tax, identical offers, non-offer, empty submission, 3 offers, hourly) | **All pass** (`backend/tests/test_edge_cases.py`) |
| Architecture: distinct agents, exclusive data, single owners, read-only views, handoffs | **86 checks pass**, 0 shared cells |
| Privacy: letter text not echoed back; no salaries, names or letter text in logs | Pass |

Before/after the 7-agent refactor: parser 195/195 → 195/195, tax 13/13 → 13/13, the same winner in all six samples.
The one approved change (removing Lifestyle's "cost of fun", which double-counted dining costs) turned the Seattle vs.
Nashville tie into a clear win for the same offer. See [eval/CHANGES.md](eval/CHANGES.md).

**Sample results** (local engine; money left over each month):

| Sample | Winner | Why |
|---|---|---|
| Finance: New York vs. Charlotte | Charlotte | NYC pays $8,000 more but leaves you $182 short each month; Charlotte leaves $1,648 |
| Tech: Austin vs. San Francisco | Austin | SF pays $27,000 more; Austin leaves $433/mo more (no state income tax, cheaper rent) |
| Accounting: Chicago vs. Dallas | Dallas | Chicago pays $3,500 more; Dallas leaves $268/mo more |
| Consulting: Phoenix vs. Denver | Denver | Higher salary *and* $51/mo more left over |
| Marketing: Seattle vs. Nashville | Seattle | Only $30/mo more left over, but a much better lifestyle fit; rents 50% higher everywhere would flip it |
| Data analyst: Tucson vs. Pittsburgh vs. Raleigh | Raleigh | Three tax systems, including Pittsburgh's city tax; $96/mo more |

## Privacy and responsible AI

- **In-memory only.** Uploaded files and text are never written to disk, logged or stored. File bytes are dropped
  as soon as parsing finishes, and results expire from the server after 30 minutes.
- **Logs** record only run id, agent, status and timing.
- **No invented numbers.** All money math is deterministic code. The app runs fully offline with a local engine.
  If an optional Claude key is ever added, Claude only extracts fields (each value must be quoted verbatim from the
  letter) and explains numbers it's given. Text with any new dollar figure is rejected.
- **"Not stated in offer" instead of guessing**, and every result shows a confidence note.
- **Simulated data is labeled** SIMULATED everywhere it appears.
- **The human stays in charge.** The student reviews the evidence, changes assumptions, and decides whether to send
  the email.
- **Safety limits:** file size and type checks, a per-visitor rate limit, a concurrency cap, a strict
  content-security policy, and letter text treated as data, never instructions.

## Run it locally

**Easiest (Mac):** double-click **`Start TrueOffer.command`**, or run `bash run.sh` in Terminal (use `bash run.sh`
if you downloaded the code from GitHub, since downloads lose the double-click permission). The first launch installs
everything; after that, your browser opens to **http://localhost:8000**. Click **Compare** on any sample to try it.

**Manual:**

```bash
# 1. Backend (Python 3.11+)
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 2. Frontend (Node 20+)
cd frontend && npm install && npm run build && cd ..

# 3. Run (serves the built UI + API on one port)
.venv/bin/uvicorn backend.main:app --port 8000
# open http://localhost:8000      (demo shortcut: http://localhost:8000/?sample=finance-nyc-clt)
```

Development mode: run `npm run dev` in `frontend/` for hot reload on :5173 (it proxies `/api` to :8000).

Rebuilding the data (optional, needs internet once): `.venv/bin/python -m backend.data.download_data`. BLS OEWS must
be downloaded by hand into `backend/data/raw/bls_oews/` (see `backend/data/raw/README.md`).

## Deploying

TrueOffer deploys as one Docker container. The `Dockerfile` builds the React app, installs the Python backend, and
loads the offline OCR models at build time, so the live site never needs an API key or outside data. The server uses
about 325 MB of memory, which fits a free hosting plan.

**Free public link with Render (all in the browser, nothing to install):**
1. Put this code in a GitHub repository. On github.com, choose **New repository → uploading an existing file**, then
   drag in the project files.
2. Go to **render.com**, sign up with your GitHub account, and choose **New → Blueprint**. Pick this repository;
   Render reads `render.yaml` automatically. Click **Apply**.
3. Wait for the first build (about 10 minutes). You get a link like `https://trueoffer.onrender.com` to share.

No secrets or API keys are needed (`LLM_MODE=off`). The free plan sleeps after 15 minutes without visitors, so the
first visit after that takes about a minute to wake up. Every visit after that is fast.

Any other Docker host works too (Hugging Face Spaces, Fly.io, Railway, Azure). The app listens on `$PORT` (default
8000) and has a health check at `GET /api/health`.

## Tech stack

- **Backend:** Python 3.12, FastAPI, pydantic v2, pandas/pyarrow, pdfplumber, pypdfium2, RapidOCR (ONNX), python-docx
- **Frontend:** React 18, TypeScript (strict), Vite, Tailwind CSS, Recharts, lucide-react, Inter
- **Streaming:** Server-Sent Events
- **Quality:** pytest (unit, architecture, edge cases), ground-truth eval, ruff, mypy, ESLint, Prettier,
  `scripts/check.sh`
- **Built with:** vibe coded with Claude Code. We designed the product, the seven agents and their hand-offs, and
  reviewed and tested every iteration; Claude Code wrote the code.

## Limitations

- Taxes assume tax year 2026, a single filer, the standard deduction, no other income, and living in the office city.
  State disability and paid-leave payroll taxes are not included.
- City costs and lifestyle cover the **52 largest U.S. metros**. Offers elsewhere still get taxes and a pay
  benchmark, but no city budget.
- BLS wages include all experience levels, so entry-level offers usually land below the median. Some job titles
  map to the closest BLS occupation; for example, "Data Analyst" maps to *Data Scientists*. The app shows the match
  and its confidence.
- Living costs are averages for a one-person household. Your own spending will differ, and the what-if sliders help
  test that.
- Equity is valued at the stated grant value. Reviews for real companies require pasting them in, because the
  built-in reviews are SIMULATED.
- Rule-based extraction handles common letter formats. Unusual wording may leave a field "not stated," and the user
  can fill it in with the manual form.

## Project structure

```
backend/
  agents/<agent>/    agent.py (CONTRACT + BaseAgent subclass) · models.py (read-only view) · tools.py (exclusive
                     data access) · prompt.md (mission / receives / returns / must NOT) · __main__.py · tests/
                     offer_parser · paycheck · cost_of_living · market · lifestyle · decision_strategist · negotiation_coach
  core/              models.py (handoff types) · agent_base.py · contracts.py · llm.py · guards.py · money.py ·
                     geo_text.py · errors.py · logging.py · config.py   (no business logic)
  orchestrator/      pipeline.py (4 stages) · views.py · merge.py · registry.py · state.py · run_store.py
  data/loaders/      one module per agent: offer_geography · tax_tables · housing_prices · wages · reviews · lifestyle
  data/              download_data.py · build_agent_tables.py · catalog.py · processed/ · samples/ · simulated/
  api/               routes.py · exports.py (email DOCX/PDF)
  tests/             test_architecture.py · test_edge_cases.py · test_api.py · run_pipeline_eval.py · worksheet
frontend/src/
  components/ui/     primitives only (Button, Card, Chip, Tabs, Slider, Term tooltip, Toast, …)
  features/          input · pipeline · results · under-the-hood
  lib/               api · types · tokens (the only place colors live) · glossary · format · useAgents
scripts/             check.sh · eval_snapshot · distinctness_report · gen_agent_contracts · make_fixtures · contrast_check
fixtures/            each agent's saved input view (run any agent alone)
docs/                AGENT_CONTRACTS.md · distinctness_matrix.md · ARCHITECTURE.md · DEMO_SCRIPT.md · audits
eval/                baseline.json (pre-refactor) · approved.json · CHANGES.md
architecture.html · Dockerfile · render.yaml · run.sh · Start TrueOffer.command
```

## Project history

| Phase | Work |
|---|---|
| 0. Scaffold & models | Repo layout; every agent's typed input/output contract in `core/models.py` |
| 1. Data layer | Downloaded and processed 12 public datasets for 52 metros; built 6 sample comparisons (13 fictional letters) with an independent tax worksheet as ground truth; generated SIMULATED reviews |
| 2. Agents | The original six agents, the deterministic finance/scoring engine, the local rules extractor and offline OCR |
| 3. Orchestrator & API | Three-stage pipeline with timeouts and degraded mode, in-memory run store, SSE progress, stateless what-if endpoint |
| 4. Frontend | Upload/paste/form input, live agent progress, results dashboard, what-ifs, details with sources, negotiation email |
| 5. QA | 102 automated tests (now 212), ground-truth evaluation (195/195 fields, exact take-home), privacy and failure tests, desktop and mobile checks |
| 6. Deployment | Dockerfile, Render blueprint, one-click local launcher |
| 7. Docs | This README, architecture page, demo guide |
| Refactor 0–6 | Audit; agent framework (contracts, read-only views, single-writer merge); one loader per agent; the Negotiation Coach split; architecture tests and the distinctness matrix; a rebuilt, accessible UI; lint/type checks and `scripts/check.sh`; these docs |

A timed 2–3 minute demo video script is in **[docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)**.

---

*TrueOffer gives estimates for comparing job offers. It is not tax, legal or financial advice. Sample companies,
offer letters and employee reviews are fictional (SIMULATED).*
