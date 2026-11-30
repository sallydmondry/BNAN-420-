import { CheckCircle2, AlertTriangle } from "lucide-react";
import type { AgentsInfo } from "../../lib/types";
import { Chip } from "../../components/ui";

/** Agents × data sources and agents × owned state fields. A distinct design has exactly one ● per row. */
export function DistinctnessMatrix({ info }: { info: AgentsInfo }) {
  const m = info.matrix;
  const ok = m.shared.length === 0;
  const grid = (title: string, rows: Record<string, string[]>) => (
    <div className="relative overflow-x-auto">
      <table className="w-full min-w-[40rem] text-xs">
        <caption className="mb-2 text-left text-sm font-semibold text-navy">{title}</caption>
        <thead>
          <tr className="border-b border-gray-200">
            <th scope="col" className="py-2 pr-2 text-left font-semibold text-gray-700">
              {title.split(" × ")[1]}
            </th>
            {info.agents.map((a) => (
              <th key={a.key} scope="col" className="px-1 py-2 text-center font-semibold text-gray-700">
                {a.number}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(rows).map(([item, owners]) => (
            <tr key={item} className="border-b border-gray-100">
              <th scope="row" className="py-1 pr-2 text-left font-normal text-gray-800">
                {item}
              </th>
              {info.agents.map((a) => (
                <td key={a.key} className="px-1 py-1 text-center">
                  {owners.includes(a.key) ? (
                    <span className="text-navy" aria-label={`${a.name} owns this`}>
                      ●
                    </span>
                  ) : (
                    <span className="sr-only">no</span>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2">
        <Chip
          tone={ok ? "blue" : "red"}
          icon={
            ok ? <CheckCircle2 className="h-3 w-3" aria-hidden /> : <AlertTriangle className="h-3 w-3" aria-hidden />
          }
        >
          {ok ? "0 shared cells" : `${m.shared.length} shared cells`}
        </Chip>
        <span className="text-xs text-gray-600">
          Columns: {info.agents.map((a) => `${a.number} ${a.name}`).join(" · ")}. Checked by automated architecture
          tests on every build.
        </span>
      </div>
      {grid("Agents × data sources", m.data_sources)}
      {grid("Agents × owned state fields", m.state_fields)}
    </div>
  );
}
