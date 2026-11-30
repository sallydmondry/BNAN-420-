import { useEffect, useRef, useState } from "react";
import { recalculate } from "../../lib/api";
import type { PipelineResult, Profile, RecalcResponse } from "../../lib/types";

export type WhatIf = Partial<Profile>;

/** What-if overrides, debounced through POST /api/recalculate (deterministic agents, no LLM). */
export function useWhatIf(result: PipelineResult) {
  const [what, setWhat] = useState<WhatIf>({});
  const [recalc, setRecalc] = useState<RecalcResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const active = Object.keys(what).length > 0;

  useEffect(() => {
    const ctx = result.recalc_context;
    if (!ctx || !active) {
      setRecalc(null);
      return;
    }
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      recalculate(ctx, what as Record<string, unknown>)
        .then((r) => {
          setRecalc(r);
          setError(null);
        })
        .catch((e: Error) => setError(e.message));
    }, 300);
    return () => window.clearTimeout(timer.current);
  }, [what, active, result.recalc_context]);

  const base = result.user_profile;
  const profile = { ...base, ...what, weights: { ...base.weights, ...(what.weights ?? {}) } } as Profile;
  return {
    profile,
    base,
    active,
    error,
    set: (p: WhatIf) => setWhat((w) => ({ ...w, ...p })),
    reset: () => setWhat({}),
    decision: recalc?.decision ?? result.decision,
    paychecks: recalc?.paychecks ?? result.paychecks,
    budgets: recalc?.city_budgets ?? result.city_budgets,
  };
}
