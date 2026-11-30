# Evaluation changes vs. baseline

`baseline.json` was recorded before the refactor (2026-11-30). Each later snapshot is compared with
`python -m scripts.eval_snapshot --compare eval/baseline.json`.

| Snapshot | Parser | Tax | Recommendations | Explanation |
|---|---|---|---|---|
| `phase1.json` | 195/195 | 13/13 | 6/6 identical | Framework only. Every recorded value identical, including sensitivity flips. |
| `phase2.json` | 195/195 | 13/13 | 5/6 identical, 1 tie → clear win (same offer) | Approved change: Lifestyle "cost of fun" removed. |
| `approved.json` | 195/195 | 13/13 | = phase2 | The accepted reference for `scripts/check.sh` from Phase 4 on. |
| `after.json` | 195/195 | 13/13 | = approved | Final run after Phase 6. 6 samples: 1.9 s cold / 1.27 s warm (baseline 3.4 s / 2.0 s). |

## Why the Phase 2 numbers moved (approved by the user, 2026-11-30)

The Lifestyle Agent's "cost of fun" dimension used BEA price parities (Cost of Living's data) and double-counted
the budget's "Dining out & entertainment" line. Removing it changes only lifestyle fit, so only the weighted
**total scores** moved. Take-home pay, rent, living costs and money left over are unchanged for every offer.

* `marketing-sea-bna`: Offer A was a tie (78.4 vs 76.5, under the 2-point tie rule) and is now a clear win
  (81.3 vs 74.3). Same offer recommended.
* Sensitivity: `consulting-phx-den` gains a rent flip; `marketing-sea-bna` loses its 401(k) flip; `data-3way`
  loses its rent flip. These follow from the new scores.

The Offer Parser no longer reads the Market Agent's review dataset to recognize company names. Accuracy stayed at
195/195 thanks to two general rules (a letterhead line such as "Acme -- offer summary", and keeping a brand-style
"Co."), covered by new tests on letters that are not samples.
