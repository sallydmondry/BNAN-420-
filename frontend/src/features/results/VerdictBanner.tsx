import { Scale, Trophy } from "lucide-react";
import type { DecisionOut } from "../../lib/types";
import { usd } from "../../lib/format";
import { Chip, Status, Term, offerBg, offerBorder } from "../../components/ui";

/** 1. Verdict: the winner, how much more money it leaves each month, and how confident we are. */
export function VerdictBanner({ d, whatIf, degraded }: { d: DecisionOut; whatIf: boolean; degraded: string[] }) {
  const w = d.winner;
  // The recommendation opens with the headline; show only what it adds.
  const rec = d.recommendation.startsWith(d.headline)
    ? d.recommendation.slice(d.headline.length).trim()
    : d.recommendation;
  const high = d.confidence >= 0.8 && !d.confidence_note.startsWith("Medium");
  return (
    <section
      className={`overflow-hidden rounded-card border border-t-4 border-gray-200 bg-white shadow-card ${w ? offerBorder(w) : "border-t-navy"}`}
    >
      <div className="flex flex-col gap-6 p-6 sm:flex-row sm:items-center sm:p-8">
        <div
          className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-card text-white ${w ? offerBg(w) : "bg-navy"}`}
        >
          {d.is_tie ? <Scale className="h-6 w-6" aria-hidden /> : <Trophy className="h-6 w-6" aria-hidden />}
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-gray-600">
            {d.is_tie ? "Too close to call" : "Best overall for you"}
            {whatIf && " · with your what-if changes"}
          </p>
          <h1 className="mt-1 text-xl font-extrabold leading-snug text-navy sm:text-2xl">{d.headline}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <Chip tone={high ? "blue" : "neutral"}>
              {high ? "High confidence" : "Medium confidence"} · {Math.round(d.confidence * 100)}%
            </Chip>
            <span className="text-sm text-gray-600">{d.confidence_note}</span>
          </div>
          {degraded.length > 0 && (
            <p className="mt-2">
              <Status kind="warn" label={`Partial result: ${degraded.join(", ")} didn't finish.`} />
            </p>
          )}
        </div>
        {w && d.monthly_advantage !== null && (
          <div className="rounded-card bg-navy-tint px-6 py-4 text-center">
            <p className="text-3xl font-extrabold tabular-nums text-navy">{usd(d.monthly_advantage, { sign: true })}</p>
            <p className="text-xs text-gray-700">
              more <Term term="money left over">money left over</Term> each month than the runner-up
            </p>
          </div>
        )}
      </div>
      {rec && <p className="border-t border-gray-200 bg-gray-50 px-6 py-4 text-sm text-gray-800 sm:px-8">{rec}</p>}
    </section>
  );
}
