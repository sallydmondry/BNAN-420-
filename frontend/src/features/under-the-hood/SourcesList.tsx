import { useEffect, useState } from "react";
import { ExternalLink, ShieldCheck } from "lucide-react";
import { getSources } from "../../lib/api";
import type { SourceTable } from "../../lib/types";

/** Every runtime dataset, which agent alone loads it, and the assumptions behind the estimates. */
export function SourcesList({ names, llmMode }: { names: Record<string, string>; llmMode: string }) {
  const [tables, setTables] = useState<[string, SourceTable][]>([]);
  useEffect(() => {
    getSources()
      .then((s) => setTables(Object.entries(s.tables).filter(([, t]) => !t.build_only && t.source)))
      .catch(() => setTables([]));
  }, []);
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <ul className="space-y-2 text-sm">
        {tables.map(([k, t]) => (
          <li key={k}>
            {t.url ? (
              <a className="text-arroyo hover:underline" href={t.url} target="_blank" rel="noreferrer noopener">
                {t.source} <ExternalLink className="inline h-3 w-3" aria-hidden />
              </a>
            ) : (
              <span className="text-gray-800">{t.source}</span>
            )}
            <span className="text-gray-600">
              {" "}
              ({t.data_year}) · loaded only by {t.agent ? (names[t.agent] ?? t.agent) : "—"}
              {t.real === false ? " · SIMULATED" : ""}
            </span>
          </li>
        ))}
      </ul>
      <div className="space-y-2 text-sm text-gray-700">
        <p className="flex gap-2">
          <ShieldCheck className="h-5 w-5 shrink-0 text-navy" aria-hidden />
          Your offers were processed in memory only. Nothing was saved, and this result expires from the server in 30
          minutes.
        </p>
        <p>
          Taxes assume tax year 2026, a single filer, the standard deduction, no other income, and that you live in the
          office city. Rent assumes a 1-bedroom when living alone, or your share of a larger unit with roommates.
        </p>
        <p>
          Money math is done by deterministic code.{" "}
          {llmMode === "claude"
            ? "Claude only writes explanations of numbers it's given."
            : "No AI model is involved in any number."}
        </p>
        <p className="font-semibold text-navy">
          All figures are estimates for comparing offers, not tax, legal or financial advice.
        </p>
      </div>
    </div>
  );
}
