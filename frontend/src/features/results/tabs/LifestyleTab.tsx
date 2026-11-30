import type { LifestyleResult } from "../../../lib/types";
import { Meter, Stat } from "../../../components/ui";

/** Lifestyle Agent output: fit score and the data behind each dimension. */
export function LifestyleTab({ l }: { l: LifestyleResult | undefined }) {
  if (!l || !l.computed) return <p className="text-sm text-gray-600">Lifestyle couldn't be scored for this city.</p>;
  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center gap-4">
        <Stat label="Lifestyle fit" value={l.fit_score !== null ? `${l.fit_score.toFixed(0)} / 100` : "—"} />
        <ul className="text-sm text-gray-700">
          {l.highlights.map((h) => (
            <li key={h}>{h}</li>
          ))}
        </ul>
      </div>
      <div className="space-y-4">
        {l.dimensions.map((d) => (
          <div key={d.dimension} className="grid gap-2 sm:grid-cols-[14rem_1fr]">
            <div>
              <p className="text-sm font-semibold text-gray-800">{d.label}</p>
              <p className="text-xs text-gray-600">Your importance: {d.weight} / 5</p>
            </div>
            <div>
              <div className="flex items-center gap-4">
                <span className="w-12 text-sm font-bold tabular-nums">
                  {d.score !== null ? d.score.toFixed(0) : "—"}
                </span>
                <Meter value={d.score} label={`${d.label} score`} />
              </div>
              <p className="mt-1 text-xs text-gray-700">
                {Object.entries(d.inputs)
                  .filter(([, v]) => v !== null && v !== undefined)
                  .map(([k, v]) => `${k.replace(/_/g, " ")}: ${typeof v === "number" ? v.toLocaleString() : String(v)}`)
                  .join(" · ")}
              </p>
              <p className="text-xs text-gray-600">
                {d.formula}
                {d.source && ` — ${d.source}`}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
