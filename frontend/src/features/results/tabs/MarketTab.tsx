import { FlaskConical } from "lucide-react";
import type { MarketResult } from "../../../lib/types";
import { ordinal, usd } from "../../../lib/format";
import { Chip, Meter, Term } from "../../../components/ui";

const POINTS: [string, keyof MarketResult["wages"], number][] = [
  ["10th", "p10", 10],
  ["25th", "p25", 25],
  ["Median", "p50", 50],
  ["75th", "p75", 75],
  ["90th", "p90", 90],
];
const pos = (p: number) => `${Math.max(0, Math.min(100, ((p - 10) / 80) * 100))}%`;

/** Market Agent output: where the salary sits in local wages, plus culture signals. */
export function MarketTab({ m }: { m: MarketResult | undefined }) {
  if (!m)
    return (
      <p className="text-sm text-gray-600">The Market Agent didn't finish, so there's no benchmark for this offer.</p>
    );
  const w = m.wages;
  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm text-gray-800">
          {m.soc_match_reason}{" "}
          <span className="text-xs text-gray-600">
            (<Term term="SOC">SOC</Term> match confidence {(m.soc_match_confidence * 100).toFixed(0)}%)
          </span>
        </p>
        {m.salary_percentile !== null && (
          <p className="mt-2 text-lg font-bold text-navy">
            This salary is around the {ordinal(m.salary_percentile)} <Term term="percentile">percentile</Term> of local
            pay for the role.
          </p>
        )}
        {m.position_notes.length > 0 && (
          <ul className="mt-2 list-disc pl-6 text-sm text-gray-700">
            {m.position_notes.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        )}
      </div>
      {w.p50 && (
        <figure>
          <div className="relative mt-6 h-3 rounded-full bg-gray-200">
            {POINTS.map(
              ([l, k, q]) =>
                w[k] !== null && (
                  <span
                    key={l}
                    className="absolute -top-6 -translate-x-1/2 text-xs font-semibold text-gray-600"
                    style={{ left: pos(q) }}
                  >
                    {l}
                  </span>
                ),
            )}
            {m.salary_percentile !== null && (
              <span
                className="absolute -top-1 h-5 w-5 -translate-x-1/2 rounded-full border-2 border-white bg-red shadow-card"
                style={{ left: pos(m.salary_percentile) }}
              />
            )}
          </div>
          <div className="relative mt-2 h-4 text-xs tabular-nums text-gray-600">
            {POINTS.map(([l, k, q]) => (
              <span key={l} className="absolute -translate-x-1/2" style={{ left: pos(q) }}>
                {usd(w[k] as number | null)}
              </span>
            ))}
          </div>
          <figcaption className="mt-4 text-xs text-gray-600">
            <Term term="OEWS">BLS OEWS</Term> May 2025, {w.area_name} ({w.area_level}). Covers all experience levels, so
            entry-level offers often sit below the median. Red dot = this offer.
          </figcaption>
        </figure>
      )}
      <div className="rounded-card border border-gray-200 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="font-semibold text-navy">Culture signals</h4>
          {m.culture.source === "simulated" && (
            <Chip tone="outline" icon={<FlaskConical className="h-3 w-3" aria-hidden />}>
              Simulated reviews · fictional company
            </Chip>
          )}
          {m.culture.source === "user_pasted" && <Chip>From reviews you pasted</Chip>}
        </div>
        <p className="mt-1 text-sm text-gray-700">{m.culture.summary}</p>
        {Object.keys(m.culture.themes).length > 0 && (
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            {Object.entries(m.culture.themes).map(([k, v]) => (
              <div key={k}>
                <div className="flex justify-between text-xs">
                  <span className="text-gray-700">{k.replace("_", "-")}</span>
                  <span className="tabular-nums text-gray-600">
                    {v > 0 ? "+" : ""}
                    {v.toFixed(2)}
                  </span>
                </div>
                <Meter value={(v + 1) * 50} label={`${k} sentiment`} />
              </div>
            ))}
          </div>
        )}
        {(m.culture.pros.length > 0 || m.culture.cons.length > 0) && (
          <div className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <p className="field-label">Common pros</p>
              <ul className="list-disc pl-6 text-gray-700">
                {m.culture.pros.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            </div>
            <div>
              <p className="field-label">Common cons</p>
              <ul className="list-disc pl-6 text-gray-700">
                {m.culture.cons.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
