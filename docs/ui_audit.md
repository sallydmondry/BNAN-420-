# UI audit (Phase 0, before cleanup)

Screenshots are in [`docs/ui_audit/`](ui_audit/), taken with Playwright driving the installed Chrome at true
viewport widths: `before_{input,pipeline,results}_{375,768,1440}.png`. The results page uses the 3-offer
sample (`/?sample=data-3way`).

No page scrolls horizontally at 375, 768 or 1440 px (`scrollWidth` equals the viewport). The issues
below are about consistency, structure and wording.

## Design tokens and color

| # | Issue | Where |
|---|---|---|
| T1 | Hard-coded hex values in components: `#0C234B` (×4), `#AB0520`, `#106AB1`, chart grays `#9CA3AF #D1D5DB #E5E7EB #6B7280 #374151`, `#1E5288`, `#378DBD`, `#81D3EB` | `types.ts` (`OFFER_COLORS`), `ResultsView.tsx` (chart, headline), `Details.tsx` (culture bars), `ui.tsx` (`ScoreBar` default) |
| T2 | Off-brand colors: `oasis #378DBD` is not in the brand list. `sky #81D3EB` should be Rain `#81CEEB`. Tinta `#03132E`, Sonoran Red `#850000` and Bougainvillea `#C62840` are not defined. | `tailwind.config.ts` |
| T3 | Rain (`#81D3EB`) is used on a **white** background as a chart fill whose legend text renders in that color ("Loans & other"). The brand rule is Rain on dark only, and the text fails AA contrast. | Money chart legend |
| T4 | The "401(k) & health (pre-tax)" legend text renders in `#D1D5DB` on white (contrast ≈ 1.5:1, fails AA) | Money chart legend |
| T5 | Two token sources disagree: CSS variables in `index.css` (`--ink`, `--muted`, `--line`, `--bg`) are barely used, and the background is set with an arbitrary `bg-[#f5f7fa]` | `index.css` |
| T6 | One-off type sizes `text-[10px]`, `text-[11px]` | `Details.tsx` (market axis, `Stat`) |

## Layout, spacing and component styles

| # | Issue | Where |
|---|---|---|
| L1 | Three radii for cards and panels (`rounded-xl`, `rounded-2xl`, `rounded-3xl`) and four card paddings (`p-4`, `p-5`, `p-5 sm:p-6`, `p-6 sm:p-8`) | hero, cards, sample tiles, offer cards, progress cards |
| L2 | Buttons: `btn-primary`, `btn-red` (Compare button only), `btn-ghost`, plus ad-hoc toggle buttons (`btn border px-3 py-1.5 text-xs` with inline colors) for offer pickers and the housing toggle. No single button set. | `InputView`, `ResultsView` (`WhatIf`), `Details` (offer picker) |
| L3 | The disabled "Compare my offers" button is pale pink (`btn-red` at 50 % opacity) and reads like an error state | `InputView` |
| L4 | Chips are styled six different ways (stated / derived / you entered / not stated / engine / SIMULATED) with no shared variant API | `ui.tsx`, `Details.tsx` |
| L5 | Two content widths (`max-w-7xl` page, `max-w-3xl` progress) plus a 340 px sidebar on results; on 768 px the results sidebar stacks *below* the scorecard, so the what-if panel is far from the numbers it changes | `App.tsx`, `ResultsView.tsx` |
| L6 | Components over 200 lines: `InputView.tsx` (271), `Details.tsx` (239), `ResultsView.tsx` (246). Tabs, slider, tooltip, toast and skeleton have no primitives. | `components/` |
| L7 | Mobile (375): the scorecard table and Under-the-hood table scroll sideways inside their cards with only one offer column visible at a time | `Scorecard`, `UnderTheHood` |
| L8 | Mobile: the money chart's y-axis labels wrap into two cramped lines at 110 px | `MoneyChart` |

## Information architecture (results page)

Current order: headline → money chart → offer cards → scorecard → (sidebar: what-if, what would flip) →
"Why" → details tabs (5) → negotiation + recruiter questions → under the hood → sources.

| # | Issue |
|---|---|
| I1 | Nine sections with no clear story; the target is Verdict → Scorecard → Breakdown tabs → What-if → Negotiation → Under the hood |
| I2 | The headline shows the monthly advantage twice: in the sentence ("$96 more per month") and in the "Monthly difference" box |
| I3 | Offer cards, the scorecard and the "Why" bullets repeat the same numbers three times (take-home, left over, comp) |
| I4 | Breakdown tabs are split by data type (Offer details, Taxes, City budget, Market & culture, Lifestyle) and don't name the agent that produced them |
| I5 | Sensitivity ("What would flip the decision?") is separated from the what-if sliders it relates to |
| I6 | Under the hood shows status, engine, confidence and log only: no contracts, no handoffs, no distinctness matrix |
| I7 | Sources are a hard-coded list in the frontend (`Extras.tsx`) that can drift from `manifest.json` |

## Pipeline screen

| # | Issue |
|---|---|
| P1 | Agent names and missions are hard-coded in `ProgressView.tsx`; they must come from the contracts API |
| P2 | In local mode a run takes about 50 ms, so the progress screen flashes and is gone. The demo never shows it. Proposed fix: keep the finished pipeline on screen with a "See results" button (and auto-advance after a short pause), with no fake delays inside agents. |
| P3 | Title says "Six agents"; the new design has seven agents in four stages |

## Copy and naming

| # | Issue | Where |
|---|---|---|
| C1 | One concept, several names: "Left over each month", "left over vs. runner-up", "Monthly difference", "Money left over". Target: always **money left over**. | Results |
| C2 | "Cheap fun" (input) vs. `cost_of_fun` / "Cost of fun" (results) | Input priorities, Lifestyle tab |
| C3 | "With roommates" (input) vs. "Roommate" (what-if) | Input, what-if |
| C4 | "Local pay rank" (card) vs. "Market position" (scorecard) vs. "Pay percentile" (progress) | Results |
| C5 | Title case and ALL-CAPS mixed in labels (`label` class uppercases every form label) | Global |
| C6 | Jargon without tooltip: "RPP", "ZORI", "OEWS", "SOC", "pct", "FICA", "effective rate" | Details tabs |
| C7 | Not-stated fields show "not stated in offer" in italics **and** a "not stated" chip: duplicated | Offer details tab |
| C8 | Recruiter questions repeat the same 3–4 generic questions for every offer | Negotiation |
| C9 | Evidence quotes include letter boilerplate ("Offer Letter Dear Riley,…") | Offer details tab |
| C10 | Footer and hero say "Six agents" | Input hero, progress, under the hood |

## Accessibility

| # | Issue |
|---|---|
| A1 | Tabs use `role="tablist"`/`role="tab"` but no `tabpanel`, `aria-controls`, or arrow-key navigation |
| A2 | Offer picker and housing toggles don't expose pressed state (`aria-pressed`) |
| A3 | Contrast failures noted in T3/T4; status chips otherwise pair icon + label + color correctly |
| A4 | Range sliders have labels; the weight sliders don't say they are relative (normalized) weights |

## Dead or unused UI and code

| # | Item |
|---|---|
| D1 | `btn-red`, `oasis`, `azurite` tokens: 1 use / 0 uses / 0 uses |
| D2 | `getHealth` in `api.ts` is exported but unused |
| D3 | CSS variables `--ink`, `--muted`, `--line` unused |

---

# After the cleanup (Phase 4)

After-screenshots: `docs/ui_audit/after_{input,pipeline,results,underthehood}_{375,768,1440}.png` (same tool, same
sample). `scrollWidth` equals the viewport at all three widths, and there are no console errors.

| # | Resolution |
|---|---|
| T1 | All colors live in `frontend/src/lib/tokens.ts`; `tailwind.config.ts` imports it. `grep` finds no hex value anywhere else in `src/`. The chart (Recharts) reads the same tokens. |
| T2 | Tailwind's color palette is *replaced* (not extended): only the brand palette (Arizona Red/Blue, Tinta, Azurite, Arroyo, Rain, Sonoran, Bougainvillea) and cool grays exist, so an off-brand class can't be written. `oasis` removed; Rain corrected to `#81CEEB`. |
| T3/T4 | Chart legend text is gray-700 for every series; Rain is never used on white (only on the navy hero). Chart segments: gray = money going out, the offer's color = money left over. |
| T5 | One token source; CSS variables and the arbitrary `bg-[#f5f7fa]` removed. |
| T6 | Type scale defined once in `tailwind.config.ts`; no arbitrary sizes in components. |
| L1 | One card (`Card`: `rounded-card`, `p-4 sm:p-6`, `shadow-card`). Inner tiles use the same radius. |
| L2/L3 | One button set (`Button`: primary / secondary / ghost; sm / md / lg). Toggles use `Segmented` with `aria-pressed`. Disabled primary is neutral gray, not pink. |
| L4 | One `Chip` with five tones. |
| L5 | One content width (`max-w-content`, 72rem). What-if is a full-width section with the sensitivity list beside the sliders. |
| L6 | `components/ui/` holds primitives only (Button, Card, Chip, Tabs, Slider, Tooltip/Term, Skeleton, Toast, Status, Field, Segmented, Meter, Stat, OfferBadge); features split into `features/{input,pipeline,results,under-the-hood}`; the largest file is 121 lines. |
| L7 | Scorecard is a table on md+ and stacked per-offer cards on phones (same rows, same order). |
| L8 | Chart labels shortened to the offer label; city names live in the scorecard header. |
| I1 | Results page is exactly: Verdict → Scorecard → Breakdown → What-if → Negotiate → Under the hood. |
| I2 | The banner shows the headline once; the recommendation shows only what it adds. |
| I3 | Offer cards and the separate "Why" section removed; reasoning sits behind "Show reasoning" in the scorecard. |
| I4 | Breakdown tabs name their agents: Money (Paycheck + Cost of Living), Market (Market Agent), Lifestyle (Lifestyle Agent), Offer terms (Offer Parser). |
| I5 | "What would flip the decision?" sits inside the What-if panel. |
| I6 | Under the hood shows each agent's contract (mission, reads, writes, data sources, must NOT, decision owned, LLM use), output summary, confidence, engine, time, log, the exact handoffs in and out, the distinctness matrix, and sources tagged with the one agent that loads each. |
| I7 | Sources come from `/api/sources` (manifest.json), not a hard-coded list. |
| P1/P3 | Pipeline cards are built from `/api/agents`: 7 agents in 4 stages, missions from the contracts. |
| P2 | The finished pipeline stays on screen with a "See your results" button (auto-advance after 3 s). No delays were added to any agent. |
| C1 | "Money left over" everywhere (scorecard, banner, chart, what-if, tooltips). |
| C2 | "Cost of fun" removed with the approved agent change. |
| C3 | "Live alone" / "With roommates" in both places. |
| C4 | "Market position (percentile)" everywhere. |
| C5 | Sentence-case headings and labels; no forced uppercase on form labels. |
| C6 | `Term` tooltips (hover and keyboard focus) for money left over, take-home pay, total compensation, effective rate, RPP, ZORI, OEWS, SOC, percentile, weighted score, simulated. |
| C7 | Not-stated fields show "not stated in offer" once, with no extra chip. |
| C10 | "Seven agents" everywhere. |
| A1 | `Tabs`: roving tabindex, ←/→/Home/End, `tabpanel` + `aria-controls`/`aria-labelledby`. Verified with a keyboard-only Playwright walk. |
| A2 | `Segmented` buttons expose `aria-pressed`; disclosures expose `aria-expanded`. |
| A3 | `python -m scripts.contrast_check`: every text/background token pair passes WCAG AA (lowest is placeholder gray-500 on white, 4.83:1). |
| A4 | Weight sliders say they are relative and rescaled to 100%. |
| D1–D3 | Unused tokens, `getHealth`, and CSS variables removed; old `components/*.tsx` deleted. |
| New | A skip link; email export (Copy / DOCX / PDF) via `/api/export/email.{docx,pdf}` (formatting only, nothing stored). |

Left as is, on purpose: C8 (the generic "salary reviews" question is relevant to every recruiter) and C9 (evidence
quotes are short windows around the matched text; trimming them is a parser change for a later pass).
