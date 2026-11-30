# Agent audit (Phase 0, before refactor)

Audit of the code on branch `refactor/distinct-agents` at the first commit (`c4e42a9`), measured against
rules R1–R7. Baseline numbers are in [`eval/baseline.json`](../eval/baseline.json): parser 195/195 fields,
tax 13/13 offers to the cent, all 6 sample recommendations recorded, 6-sample warm run ≈ 2.0 s.

## 1. What each agent actually does today

| # | Agent (file) | What it really does | Data it loads | State it writes | Overlaps with |
|---|---|---|---|---|---|
| 1 | Offer Parser (`agents/offer_parser.py` + `services/rules_extractor.py`, `services/text_extract.py`) | Reads PDF/OCR/text/form; extracts fields; resolves office city → metro; derives `office_state` from the metro; turns hourly form input into annual salary | `data/lookups` (metros, place gazetteer, state names); **`data/simulated/reviews.json`** (list of fictional company names, used to spot the company) | `parsed[offer_id]` | **Market** (reads Market's review dataset to recognize company names); **Paycheck** (hourly → annual is also re-done in `core/finance.annual_salary`) |
| 2 | Tax & Take-Home (`agents/tax_agent.py`) | Wraps `core/finance.compute_tax` and writes an explanation | Tax tables, indirectly through `core/finance` → `data/lookups` | `tax` | **Orchestrator** computes its inputs: gross salary (`finance.annual_salary`) and the health premium with the KFF default (`finance.health_premium_monthly`) |
| 3 | Cost of Living (`agents/cost_of_living_agent.py`) | Wraps `core/finance.compute_budget` and writes an explanation | ZORI, ACS rent, BLS CE, BEA RPP, indirectly through `core/finance` | `col` | **Decision** (re-computes budgets for what-ifs and sensitivity); **Lifestyle** (BEA RPP) |
| 4 | Market & Company (`agents/market_agent.py`) | Maps title → SOC; percentile in OEWS; culture from simulated or pasted reviews; "leverage points" | OEWS (via `lookups._pq`, a private function), `reviews.json` | `market` | **Negotiation**: leverage points include advice ("negotiate on signing bonus rather than base"); **Parser** reads its review file |
| 5 | Lifestyle Fit (`agents/lifestyle_agent.py`) | Scores six dimensions with percentile ranks and a priority-weighted fit | metros, metro_stats (ACS age/commute), climate, outdoors, **BEA RPP** (via `city_profile`), place gazetteer (home city) | `lifestyle` | **Cost of Living**: the "cost of fun" dimension uses BEA RPP services prices. That data is Cost of Living's, and it double-counts the budget's "Dining out & entertainment" line. That breaks "touch no money numbers". |
| 6 | Decision Strategist (`agents/decision_agent.py` + `core/scoring.py` + `core/finance.py`) | Builds recalc context; total comp; **re-computes taxes and budgets** when missing (and always, for the 6 sensitivity levers); money left over; scorecard; tie; headline; recommendation; reasoning; sensitivity; **negotiation email**; **recruiter questions** | Tax tables, rent, CE, RPP (via `core/finance` → `data/lookups`) | `decision` | **Paycheck + Cost of Living** (sensitivity and `/api/recalculate` call `finance.compute_tax` / `compute_budget` directly); **Negotiation Coach** (email + questions are a separate job) |

## 2. Business logic hiding outside agents

| Location | Logic | Belongs to |
|---|---|---|
| `core/finance.py` | Annual salary, expected bonus, 401(k) match, total comp, health premium default, tax wrapper, budget, money left over | Paycheck (pay, taxes, comp), Cost of Living (budget), Strategist (money left over) |
| `core/scoring.py` | Scorecard, ranking, tie, headline, sensitivity. Also re-computes taxes and budgets through `core/finance` | Strategist; the tax and budget recomputes must go |
| `services/orchestrator.py` | Builds each agent's input with domain decisions: `finance.annual_salary`, state fallback `location.state or office_state`, `finance.health_premium_monthly`, profile → remote-city hint; summary strings format dollar figures | Paycheck / Parser; summaries should come from each agent's own output |
| `api/routes.py` | `/api/recalculate` → `scoring.recalculate` (tax + budget + score, all in core); `/api/metros` and `/api/health` read `data/lookups` directly | Orchestrator should re-run agents 2, 3, 6 deterministically; metro list from the Parser's tools |
| `data/lookups.py` | One loader for **every** dataset (tax, rent, RPP, CE, OEWS, metros, places, climate, parks), imported by `core/finance`, the parser, the extractor, market and lifestyle | Split into one loader per agent |
| `processed/metro_stats.parquet` | One file mixes rent (ACS rent by bedrooms, ZORI → Cost of Living) with demographics (age 22–34, commute → Lifestyle) | Split into `rent.parquet` and `demographics.parquet` |
| Frontend `ProgressView.tsx` | Agent names and missions hard-coded | Pull from contracts via API |
| Frontend `Extras.tsx` (`SOURCES`) | Source list hard-coded (duplicates `manifest.json`) | `/api/sources` |
| Frontend `InputView.tsx` | Readiness rule (2 offers, text > 40 chars, salary + city for forms) duplicates backend validation | OK as UX hint; backend stays authoritative |
| Frontend `ResultsView.tsx` | "Loans & other" = loans + extras; clamps left over at 0 for the chart | Display only; acceptable, but loans and extras will now come as budget lines |

No hard-coded results, no placeholder outputs and no secrets were found.

## 3. Proposed final map

Differences from the target map in the brief are marked **Δ**. Everything else matches section 2 of the brief.

| # | Agent | Mission | Exclusive knowledge | Reads | Writes |
|---|---|---|---|---|---|
| 1 | Offer Parser | Extracts structured offer terms from each offer document. | Offer text/PDF/image, offline OCR, Claude vision fallback, **metro registry + place→metro crosswalk Δ** | raw_offers, **user_profile.remote_city Δ** (only for fully-remote offers) | parsed_offers (terms + resolved metro) |
| 2 | Paycheck Agent | Calculates take-home pay after federal, FICA, state and local taxes and pre-tax 401(k). | IRS + state + local tax tables, **KFF health-premium default Δ** | parsed_offers (pay terms + location), user_profile (contribution %, health premium, **bonus payout %, raise % Δ**) | paychecks (take-home, tax lines, **total comp Δ**, **take-home at 0 % / 15 % contribution for sensitivity Δ**) |
| 3 | Cost of Living Agent | Prices a realistic monthly budget for each city given the user's housing choice. | ZORI, ACS rent, BLS CE, BEA RPP | parsed_offers (location), user_profile (housing, roommates, rent what-if, loans, extras) | city_budgets (**incl. the budget for the other housing choice, for sensitivity Δ**) |
| 4 | Market Agent | Benchmarks each salary against BLS wage data and summarizes company review signals. | OEWS, SIMULATED reviews | parsed_offers (title, base, location, company), **user-pasted reviews Δ** | market_benchmarks (factual position notes only; advice moves to the Coach) |
| 5 | Lifestyle Agent | Scores each city against the user's lifestyle priorities. | NOAA normals, ACS age + commute, NPS parks, **place + metro coordinates Δ** | parsed_offers (location), user_profile (priorities, home city) | lifestyle_scores, **5 dimensions: "cost of fun" removed Δ** |
| 6 | Decision Strategist | Combines every agent's output into a weighted scorecard, a recommendation, and a sensitivity analysis. | Scoring weights + formula only | paychecks, city_budgets, market_benchmarks, lifestyle_scores, user_profile.weights, **parsed_offers identity only (label, company, title, metro) Δ** | decision (money left over, scorecard, winner/tie, headline, recommendation, sensitivity) |
| 7 | Negotiation Coach | Writes the negotiation email and recruiter questions for the user's chosen offer. | Negotiation playbook prompt | decision, market_benchmarks, parsed_offers | negotiation (email + **questions for every offer, as today Δ**) |

How the hard cases are handled under this map:

* **Sensitivity without re-computing taxes or rent.** The Strategist currently re-runs tax and budget math for each lever. Instead, Paycheck returns take-home at 0 % and 15 % contribution (and comp at 0 % and 150 % bonus payout). Cost of Living returns the budget for the other housing choice. The rent lever stress-tests the rent figure Cost of Living handed over, scaled by ±x %. The Strategist never opens a tax table or a rent file.
* **What-if sliders** (`/api/recalculate`). The orchestrator re-runs the deterministic core of Paycheck, Cost of Living and the Strategist, with no LLM. Same code paths, so the sliders still agree with the report.
* **Geography.** The parser needs "which metro is this city in" and Lifestyle needs "how far is home". Both come from the Census Gazetteer. At build time it is split into a name→metro crosswalk (Parser only, no coordinates) and a coordinates table (Lifestyle only, no metro assignment). Each agent gets only the slice it needs; the docs say plainly that both derive from the same Census file.
* **Loans and extras** become user-entered lines in the Cost of Living budget, as the brief's map says. Money left over is then simply take-home − budget total, computed only by the Strategist.

## 4. Measured impact of the two behavior-changing fixes

| Change | Effect on baseline |
|---|---|
| Remove Lifestyle "cost of fun" (it uses Cost of Living's BEA RPP data and double-counts dining/entertainment) | Winners unchanged in 6/6 samples. `marketing-sea-bna` goes from **A (tie, 1.9 pts)** to **A (clear, 7 pts)**. Some sensitivity flips change (e.g. `consulting-phx-den` gains a rent flip). |
| Stop the Parser reading Market's review file for company names | 4 company fields lost (191/195) until the rules extractor is improved. Plan: recover all 4 with better letterhead, signature and "join X" patterns, and verify on the unseen-letter tests so it is not overfit. |
