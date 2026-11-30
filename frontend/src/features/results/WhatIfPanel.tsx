import { AlertTriangle, RotateCcw } from "lucide-react";
import type { Profile, Sensitivity, Weights } from "../../lib/types";
import { usd } from "../../lib/format";
import { Button, Card, Segmented, Slider, Status } from "../../components/ui";
import type { WhatIf } from "./useWhatIf";

const WEIGHTS: [keyof Weights, string][] = [
  ["money_left_over", "Money left over"],
  ["total_comp", "Total compensation"],
  ["lifestyle", "Lifestyle fit"],
  ["market_position", "Market position"],
  ["culture", "Culture"],
];

/** 4. What-if: change an assumption and the deterministic agents recalculate instantly (no LLM). */
export function WhatIfPanel({
  profile,
  base,
  sensitivity,
  active,
  error,
  set,
  reset,
}: {
  profile: Profile;
  base: Profile;
  sensitivity: Sensitivity[];
  active: boolean;
  error: string | null;
  set: (p: WhatIf) => void;
  reset: () => void;
}) {
  const w = profile.weights;
  return (
    <Card
      title="What if…"
      agent="Paycheck · Cost of Living · Decision Strategist"
      description="Move a slider and those three agents re-run instantly. No AI is involved in any number."
      action={
        active ? (
          <Button size="sm" onClick={reset} icon={<RotateCcw className="h-4 w-4" />}>
            Reset
          </Button>
        ) : undefined
      }
    >
      <div className="grid gap-8 lg:grid-cols-[1fr_1fr_1fr]">
        <div className="space-y-4">
          <div>
            <span className="field-label">Housing</span>
            <Segmented
              label="Housing"
              value={profile.housing}
              onChange={(h) => set({ housing: h })}
              options={[
                { key: "alone", label: "Live alone" },
                { key: "roommates", label: "With roommates" },
              ]}
            />
          </div>
          <Slider
            label="Rents everywhere"
            value={profile.rent_adjust_pct}
            min={-30}
            max={50}
            step={5}
            format={(v) => `${v > 0 ? "+" : ""}${v}%`}
            onChange={(v) => set({ rent_adjust_pct: v })}
          />
          <Slider
            label="Bonus actually paid"
            value={profile.bonus_payout_pct}
            min={0}
            max={150}
            step={10}
            format={(v) => `${v}% of target`}
            onChange={(v) => set({ bonus_payout_pct: v })}
          />
          <Slider
            label="Your 401(k) contribution"
            value={profile.contribution_401k_pct}
            min={0}
            max={20}
            format={(v) => `${v}%`}
            onChange={(v) => set({ contribution_401k_pct: v })}
          />
          <Slider
            label="Student loans"
            value={profile.student_loan_monthly}
            min={0}
            max={1500}
            step={25}
            format={(v) => `${usd(v)} / mo`}
            onChange={(v) => set({ student_loan_monthly: v })}
          />
          <Slider
            label="Annual raise"
            value={profile.annual_raise_pct}
            min={0}
            max={10}
            step={0.5}
            format={(v) => `${v}%`}
            onChange={(v) => set({ annual_raise_pct: v })}
          />
        </div>
        <div className="space-y-4">
          <p className="field-label">
            Scorecard weights <span className="font-normal text-gray-600">(relative; they're rescaled to 100%)</span>
          </p>
          {WEIGHTS.map(([k, l]) => (
            <Slider
              key={k}
              label={l}
              value={w[k]}
              min={0}
              max={60}
              step={5}
              onChange={(v) => set({ weights: { ...w, [k]: v } })}
            />
          ))}
          {active && (
            <p className="text-xs text-gray-600">
              Original: {base.housing === "alone" ? "living alone" : "with roommates"}, {base.contribution_401k_pct}%
              401(k), {usd(base.student_loan_monthly)} / mo loans.
            </p>
          )}
          {error && (
            <p className="flex gap-1 text-xs text-red">
              <AlertTriangle className="h-4 w-4" aria-hidden />
              {error}
            </p>
          )}
        </div>
        <div>
          <h3 className="text-base font-bold text-navy">What would flip the decision?</h3>
          <p className="mt-1 text-xs text-gray-600">
            The Decision Strategist re-scored the offers with alternatives the other agents already priced.
          </p>
          <ul className="mt-4 space-y-4">
            {sensitivity.map((s) => (
              <li key={s.lever} className="text-sm">
                <Status kind={s.flips ? "warn" : "done"} label={s.flips ? "Could flip" : "Holds"} />
                <p className={s.flips ? "mt-1 font-medium text-gray-900" : "mt-1 text-gray-700"}>{s.statement}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </Card>
  );
}
