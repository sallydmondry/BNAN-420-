import type { CityBudget, Row, TaxResult } from "../../../lib/types";
import { usd } from "../../../lib/format";
import { Stat, Term } from "../../../components/ui";
import { MoneyChart } from "../MoneyChart";
import { Source } from "./Source";

/** Paycheck Agent (taxes, take-home) + Cost of Living Agent (rent, living costs) for the selected offer. */
export function MoneyTab({
  rows,
  tax,
  budget,
}: {
  rows: Row[];
  tax: TaxResult | undefined;
  budget: CityBudget | undefined;
}) {
  return (
    <div className="space-y-8">
      <MoneyChart rows={rows} />
      <div className="grid gap-8 lg:grid-cols-2">
        <section>
          <p className="text-xs font-semibold uppercase tracking-wide text-arroyo">Paycheck Agent</p>
          <h3 className="text-base font-bold text-navy">Paycheck</h3>
          {!tax || !tax.computed ? (
            <p className="mt-2 text-sm text-gray-600">
              Taxes couldn't be computed because the salary is not stated in the offer.
            </p>
          ) : (
            <>
              <p className="mt-2 text-sm text-gray-800">{tax.explanation}</p>
              <div className="mt-4 grid grid-cols-2 gap-2">
                <Stat label="Gross salary" value={usd(tax.gross_salary)} />
                <Stat label={<Term term="take-home pay">Take-home / month</Term>} value={usd(tax.take_home_monthly)} />
                <Stat label="Total tax / year" value={usd(tax.total_tax)} />
                <Stat
                  label={<Term term="effective rate">Effective rate</Term>}
                  value={`${(tax.effective_rate * 100).toFixed(1)}%`}
                />
              </div>
              <Lines
                items={tax.lines.map((l) => ({
                  k: l.label,
                  label: l.label,
                  amount: `${usd(l.annual)} / yr`,
                  formula: l.formula,
                  source: l.source,
                }))}
              />
              <ul className="mt-2 list-disc pl-6 text-xs text-gray-600">
                {tax.assumptions.map((a) => (
                  <li key={a}>{a}</li>
                ))}
              </ul>
            </>
          )}
        </section>
        <section>
          <p className="text-xs font-semibold uppercase tracking-wide text-arroyo">Cost of Living Agent</p>
          <h3 className="text-base font-bold text-navy">City budget</h3>
          {!budget || !budget.computed ? (
            <p className="mt-2 text-sm text-gray-600">
              This city isn't in TrueOffer's 52-metro dataset, so a budget couldn't be estimated.
            </p>
          ) : (
            <>
              <p className="mt-2 text-sm text-gray-800">{budget.explanation}</p>
              <div className="mt-4 grid grid-cols-2 gap-2">
                <Stat label="Rent / month" value={usd(budget.rent_monthly)} />
                <Stat label="Living costs / month" value={usd(budget.living_costs_monthly)} />
                <Stat
                  label={
                    <>
                      Prices vs. U.S. (<Term term="RPP">RPP</Term>)
                    </>
                  }
                  value={budget.rpp_all ? `${budget.rpp_all.toFixed(0)}` : "—"}
                  note="U.S. = 100"
                />
                <Stat
                  label={
                    <>
                      Rent trend (<Term term="ZORI">ZORI</Term>)
                    </>
                  }
                  value={
                    budget.zori_yoy_pct !== null
                      ? `${budget.zori_yoy_pct > 0 ? "+" : ""}${budget.zori_yoy_pct.toFixed(1)}%`
                      : "—"
                  }
                  note="past 12 months"
                />
              </div>
              <Lines
                items={budget.lines.map((l) => ({
                  k: l.key,
                  label: l.label,
                  amount: `${usd(l.monthly)} / mo`,
                  formula: l.formula,
                  source: l.source,
                }))}
              />
            </>
          )}
        </section>
      </div>
    </div>
  );
}

function Lines({
  items,
}: {
  items: { k: string; label: string; amount: string; formula: string; source: TaxResult["lines"][number]["source"] }[];
}) {
  return (
    <dl className="mt-4 divide-y divide-gray-100">
      {items.map((l) => (
        <div key={l.k} className="py-2">
          <div className="flex justify-between gap-4 text-sm">
            <dt className="font-medium text-gray-800">{l.label}</dt>
            <dd className="font-semibold tabular-nums">{l.amount}</dd>
          </div>
          <p className="text-xs text-gray-600">{l.formula}</p>
          <Source s={l.source} />
        </div>
      ))}
    </dl>
  );
}
