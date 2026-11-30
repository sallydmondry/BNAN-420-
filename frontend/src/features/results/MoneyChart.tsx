import { Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Row } from "../../lib/types";
import { usd } from "../../lib/format";
import { chartColor, offerColor, neutral } from "../../lib/tokens";

const SEGMENTS: [string, string][] = [
  ["Taxes", chartColor.taxes],
  ["Pre-tax 401(k) and health", chartColor.pretax],
  ["Rent", chartColor.rent],
  ["Living costs", chartColor.living],
  ["Loans and other", chartColor.fixed],
];

/** Where each month's gross pay goes. Gray = money going out; the offer's color = money left over. */
export function MoneyChart({ rows }: { rows: Row[] }) {
  const data = rows.map((r) => ({
    name: `${r.label}`,
    id: r.offer_id,
    Taxes: r.taxes_monthly ?? 0,
    "Pre-tax 401(k) and health": r.pretax_savings_monthly ?? 0,
    Rent: r.rent_monthly ?? 0,
    "Living costs": r.living_costs_monthly ?? 0,
    "Loans and other": r.loans_monthly + r.extras_monthly,
    "Money left over": Math.max(0, r.left_over_monthly ?? 0),
  }));
  const summary = rows.map((r) => `${r.label}: ${usd(r.left_over_monthly)} money left over`).join("; ");
  return (
    <figure>
      <div className="h-56 w-full" role="img" aria-label={`Monthly pay by category for each offer. ${summary}`}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ left: 0, right: 16, top: 4, bottom: 4 }}>
            <CartesianGrid horizontal={false} stroke={chartColor.grid} />
            <XAxis type="number" tickFormatter={(v: number) => usd(v)} fontSize={12} stroke={chartColor.axis} />
            <YAxis type="category" dataKey="name" width={72} fontSize={12} stroke={chartColor.axis} />
            <Tooltip formatter={(v: number) => usd(v)} cursor={{ fill: neutral[100] }} />
            <Legend
              wrapperStyle={{ fontSize: 12 }}
              formatter={(v: string) => <span style={{ color: neutral[700] }}>{v}</span>}
            />
            {SEGMENTS.map(([k, c]) => (
              <Bar key={k} dataKey={k} stackId="a" fill={c} stroke={neutral[0]} isAnimationActive={false} />
            ))}
            <Bar dataKey="Money left over" stackId="a" fill={offerColor.A} isAnimationActive={false}>
              {data.map((d) => (
                <Cell key={d.id} fill={offerColor[d.id]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-2 text-xs text-gray-600">
        Gross monthly pay. Gray segments are money going out; the colored segment is the money left over.
      </figcaption>
    </figure>
  );
}
