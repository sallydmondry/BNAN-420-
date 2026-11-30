"""Ground-truth evaluation snapshot: run every SIMULATED sample through the full pipeline and record
parser accuracy, tax accuracy, the recommendation per sample, and pipeline time.

    .venv/bin/python -m scripts.eval_snapshot --out eval/baseline.json
    .venv/bin/python -m scripts.eval_snapshot --compare eval/baseline.json --out eval/after.json

``--compare`` exits non-zero if parser/tax accuracy drops or any recommendation changes.
Only computed numbers are written (no offer text), and samples are fictional.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("LLM_MODE", "off")

from backend.core.models import UserProfile
from backend.orchestrator.pipeline import run_pipeline
from backend.tests.run_pipeline_eval import _eq, _got, load_samples, sample_inputs

TIMING_RUNS = 3


def _take_home(state: Any, offer_id: str) -> float | None:
    """Annual take-home for one offer."""
    r = next((x for x in (state.paychecks.results if state.paychecks else []) if x.offer_id == offer_id), None)
    return r.take_home_annual if r is not None and r.computed else None


async def snapshot() -> dict[str, Any]:
    """Run all samples once for accuracy/results, then TIMING_RUNS more for warm timing."""
    data = load_samples()
    truth = data["truth"]["offers"]
    out: dict[str, Any] = {"samples": {}, "parser": {}, "tax": {}, "timing_ms": {}}
    f_total = f_ok = t_total = t_ok = 0
    cold_t0 = time.perf_counter()
    for s in data["samples"]:
        state = await run_pipeline("eval" + s["id"], UserProfile(**s["profile"]), sample_inputs(s), {}, lambda _e: None)
        d = state.decision
        rows = sorted(d.scorecard, key=lambda r: r.rank or 9) if d else []
        offers = {}
        for o in s["offers"]:
            gt = truth[o["key"]]
            p = state.parsed_offers.get(o["offer_id"])
            got = _got(p.fields) if p else {}
            for k, v in gt["fields"].items():
                f_total += 1
                f_ok += int(bool(got) and _eq(got.get(k), v))
            th = _take_home(state, o["offer_id"])
            t_total += 1
            t_ok += int(th is not None and abs(th - gt["take_home"]["take_home_annual"]) <= 0.02)
        for r in rows:
            offers[r.offer_id] = {
                "rank": r.rank,
                "total_score": r.total_score,
                "take_home_monthly": r.take_home_monthly,
                "rent_monthly": r.rent_monthly,
                "living_costs_monthly": r.living_costs_monthly,
                "left_over_monthly": r.left_over_monthly,
                "comp_3yr": r.comp_3yr,
                "market_percentile": r.market_percentile,
                "lifestyle_score": r.lifestyle_score,
                "culture_rating": r.culture_rating,
            }
        out["samples"][s["id"]] = {
            "winner": d.winner if d else None,
            "is_tie": d.is_tie if d else None,
            "headline": d.headline if d else None,
            "monthly_advantage": d.monthly_advantage if d else None,
            "flips": sorted(x.lever for x in d.sensitivity if x.flips) if d else [],
            "degraded": state.degraded,
            "offers": offers,
        }
    cold_ms = int((time.perf_counter() - cold_t0) * 1000)
    warm: list[int] = []
    for _ in range(TIMING_RUNS):
        t0 = time.perf_counter()
        for s in data["samples"]:
            await run_pipeline("time" + s["id"], UserProfile(**s["profile"]), sample_inputs(s), {}, lambda _e: None)
        warm.append(int((time.perf_counter() - t0) * 1000))
    out["parser"] = {"correct": f_ok, "total": f_total, "accuracy": round(f_ok / max(1, f_total), 4)}
    out["tax"] = {"correct": t_ok, "total": t_total, "accuracy": round(t_ok / max(1, t_total), 4)}
    out["timing_ms"] = {
        "all_6_samples_cold": cold_ms,
        "all_6_samples_warm_median": int(statistics.median(warm)),
        "warm_runs": warm,
    }
    out["created"] = time.strftime("%Y-%m-%d %H:%M:%S")
    return out


def compare(base: dict[str, Any], now: dict[str, Any]) -> list[str]:
    """Human-readable regressions (empty list = matches or beats baseline)."""
    problems = []
    for k in ("parser", "tax"):
        if now[k]["correct"] < base[k]["correct"]:
            problems.append(f"{k} accuracy dropped: {base[k]['correct']} -> {now[k]['correct']}")
    for sid, b in base["samples"].items():
        n = now["samples"].get(sid)
        if n is None:
            problems.append(f"{sid}: missing")
            continue
        if (b["winner"], b["is_tie"]) != (n["winner"], n["is_tie"]):
            problems.append(
                f"{sid}: recommendation changed {b['winner']}{' (tie)' if b['is_tie'] else ''} -> "
                f"{n['winner']}{' (tie)' if n['is_tie'] else ''}"
            )
        for oid, bo in b["offers"].items():
            no = n["offers"].get(oid, {})
            for key in ("take_home_monthly", "rent_monthly", "left_over_monthly", "total_score"):
                x, y = bo.get(key), no.get(key)
                if (x is None) != (y is None) or (x is not None and abs(x - y) > 0.051):
                    problems.append(f"{sid} offer {oid} {key}: {x} -> {y}")
    return problems


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--compare", type=Path)
    a = ap.parse_args()
    snap = asyncio.run(snapshot())
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(snap, indent=2) + "\n")
    print(
        f"parser {snap['parser']['correct']}/{snap['parser']['total']} · tax {snap['tax']['correct']}/"
        f"{snap['tax']['total']} · 6 samples cold {snap['timing_ms']['all_6_samples_cold']} ms, warm median "
        f"{snap['timing_ms']['all_6_samples_warm_median']} ms"
    )
    for sid, s in snap["samples"].items():
        print(f"  {sid:20} winner {s['winner']}{' (tie)' if s['is_tie'] else ''}  flips={s['flips']}")
    if a.compare:
        problems = compare(json.loads(a.compare.read_text()), snap)
        print(f"\nvs {a.compare.name}: " + ("MATCHES" if not problems else f"{len(problems)} difference(s)"))
        for p in problems:
            print("  - " + p)
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
