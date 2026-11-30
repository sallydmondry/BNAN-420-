import { useState, type ReactNode } from "react";
import { FlaskConical } from "lucide-react";
import type { DecisionOut, Row } from "../../lib/types";
import { ordinal, usd } from "../../lib/format";
import { Button, Card, Chip, Meter, OfferTag, Term } from "../../components/ui";

interface Line {
  key: string;
  label: ReactNode;
  cell: (r: Row) => ReactNode;
  strong?: boolean;
}

const money = (v: number | null) => <span className="tabular-nums">{v === null ? "—" : usd(v)}</span>;

const NUMBERS: Line[] = [
  {
    key: "left",
    label: (
      <>
        <Term term="money left over">Money left over</Term> / month
      </>
    ),
    strong: true,
    cell: (r) => (
      <span
        className={`text-xl font-extrabold tabular-nums ${r.left_over_monthly !== null && r.left_over_monthly < 0 ? "text-red" : "text-navy"}`}
      >
        {usd(r.left_over_monthly)}
      </span>
    ),
  },
  {
    key: "take",
    label: (
      <>
        <Term term="take-home pay">Take-home pay</Term> / month
      </>
    ),
    cell: (r) => money(r.take_home_monthly),
  },
  { key: "rent", label: "Rent / month", cell: (r) => money(r.rent_monthly) },
  { key: "living", label: "Living costs / month", cell: (r) => money(r.living_costs_monthly) },
  { key: "fixed", label: "Loans and other / month", cell: (r) => money(r.loans_monthly + r.extras_monthly) },
  {
    key: "comp",
    label: (
      <>
        <Term term="total compensation">Total compensation</Term> (3 years)
      </>
    ),
    cell: (r) => money(r.comp_3yr),
  },
  {
    key: "market",
    label: (
      <>
        Market position (<Term term="percentile">percentile</Term>)
      </>
    ),
    cell: (r) => (r.market_percentile !== null ? `~${ordinal(r.market_percentile)}` : "—"),
  },
  {
    key: "life",
    label: "Lifestyle fit",
    cell: (r) => (r.lifestyle_score !== null ? `${r.lifestyle_score.toFixed(0)} / 100` : "—"),
  },
  {
    key: "culture",
    label: (
      <>
        Culture (<Term term="simulated">simulated</Term> reviews)
      </>
    ),
    cell: (r) => (r.culture_rating !== null ? `${r.culture_rating.toFixed(1)} / 5` : "—"),
  },
];

function scoreLines(rows: Row[]): Line[] {
  const comps = rows[0]?.components ?? [];
  return [
    ...comps.map((c): Line => ({
      key: `c-${c.key}`,
      label: `${c.label} · ${Math.round(c.weight * 100)}%`,
      cell: (r) => {
        const rc = r.components.find((x) => x.key === c.key);
        return (
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="w-8 text-sm font-semibold tabular-nums">{rc ? rc.score.toFixed(0) : "—"}</span>
              <Meter value={rc?.score ?? null} offer={r.offer_id} label={`${c.label} score for ${r.label}`} />
            </div>
            <p className="mt-1 text-xs text-gray-600">{rc?.basis}</p>
          </div>
        );
      },
    })),
    {
      key: "total",
      label: <Term term="weighted score">Weighted score</Term>,
      strong: true,
      cell: (r) => (
        <span className="text-lg font-extrabold tabular-nums text-navy">
          {r.total_score?.toFixed(1) ?? "—"} <span className="text-sm font-semibold text-gray-600">#{r.rank}</span>
        </span>
      ),
    },
  ];
}

/** 2. Scorecard: one column per offer, the same rows in the same order (stacked per offer on phones). */
export function Scorecard({ d }: { d: DecisionOut }) {
  const [why, setWhy] = useState(false);
  const rows = [...d.scorecard].sort((a, b) => (a.rank ?? 9) - (b.rank ?? 9));
  const blocks: [string, Line[]][] = [
    ["The numbers", NUMBERS],
    ["The score", scoreLines(rows)],
  ];
  return (
    <Card
      agent="Decision Strategist"
      title="Scorecard"
      description="Money from the Paycheck and Cost of Living agents, plus market, lifestyle and culture signals, weighted by your priorities."
      action={
        <Button variant="ghost" size="sm" onClick={() => setWhy(!why)} aria-expanded={why}>
          {why ? "Hide reasoning" : "Show reasoning"}
        </Button>
      }
    >
      {why && (
        <ul className="mb-6 list-disc space-y-1 pl-6 text-sm text-gray-700">
          {d.reasoning.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
      )}
      <div className="relative hidden overflow-x-auto md:block">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left">
              <th className="w-56 py-2 pr-4" scope="col">
                <span className="sr-only">Row</span>
              </th>
              {rows.map((r) => (
                <th key={r.offer_id} scope="col" className="py-2 pr-4 align-top font-normal">
                  <OfferTag id={r.offer_id} label={r.label} />
                  <p className="mt-1 font-semibold text-navy">{r.company}</p>
                  <p className="text-xs text-gray-600">
                    {r.job_title} · {r.metro_name}
                  </p>
                </th>
              ))}
            </tr>
          </thead>
          {blocks.map(([title, lines]) => (
            <tbody key={title}>
              <tr>
                <th
                  colSpan={rows.length + 1}
                  scope="colgroup"
                  className="pb-1 pt-4 text-left text-xs font-semibold uppercase tracking-wide text-gray-600"
                >
                  {title}
                </th>
              </tr>
              {lines.map((l) => (
                <tr key={l.key} className="border-b border-gray-100 align-top">
                  <th
                    scope="row"
                    className={`py-2 pr-4 text-left ${l.strong ? "font-bold text-navy" : "font-medium text-gray-700"}`}
                  >
                    {l.label}
                  </th>
                  {rows.map((r) => (
                    <td key={r.offer_id} className="py-2 pr-4">
                      {l.cell(r)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          ))}
        </table>
      </div>
      <div className="space-y-4 md:hidden">
        {rows.map((r) => (
          <div key={r.offer_id} className="rounded-card border border-gray-200 p-4">
            <OfferTag id={r.offer_id} label={r.label} />
            <p className="mt-1 font-semibold text-navy">{r.company}</p>
            <p className="text-xs text-gray-600">
              {r.job_title} · {r.metro_name}
            </p>
            {blocks.map(([title, lines]) => (
              <dl key={title} className="mt-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-gray-600">{title}</p>
                {lines.map((l) => (
                  <div key={l.key} className="flex items-start justify-between gap-4 border-b border-gray-100 py-2">
                    <dt className={`text-sm ${l.strong ? "font-bold text-navy" : "text-gray-700"}`}>{l.label}</dt>
                    <dd className="min-w-0 max-w-[60%] text-right text-sm">{l.cell(r)}</dd>
                  </div>
                ))}
              </dl>
            ))}
          </div>
        ))}
      </div>
      {rows.some((r) => r.missing.length > 0) && (
        <p className="mt-4 text-xs text-gray-600">
          Missing data scored a neutral 50:{" "}
          {rows
            .filter((r) => r.missing.length)
            .map((r) => `${r.label} (${r.missing.join(", ")})`)
            .join("; ")}
          .
        </p>
      )}
      {rows.some((r) => r.culture_rating !== null) && (
        <p className="mt-2">
          <Chip tone="outline" icon={<FlaskConical className="h-3 w-3" aria-hidden />}>
            Culture ratings come from simulated reviews of fictional companies
          </Chip>
        </p>
      )}
    </Card>
  );
}
