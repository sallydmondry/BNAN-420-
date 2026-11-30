import { useState } from "react";
import type { CityBudget, OfferId, PipelineResult, Row, TaxResult } from "../../lib/types";
import { Card, Segmented, Tabs } from "../../components/ui";
import { LifestyleTab } from "./tabs/LifestyleTab";
import { MarketTab } from "./tabs/MarketTab";
import { MoneyTab } from "./tabs/MoneyTab";
import { OfferTermsTab } from "./tabs/OfferTermsTab";

type TabKey = "terms" | "money" | "market" | "lifestyle";
const TABS = [
  { key: "money" as const, label: "Money", sublabel: "Paycheck + Cost of Living" },
  { key: "market" as const, label: "Market", sublabel: "Market Agent" },
  { key: "lifestyle" as const, label: "Lifestyle", sublabel: "Lifestyle Agent" },
  { key: "terms" as const, label: "Offer terms", sublabel: "Offer Parser" },
];

/** 3. Breakdown: each tab is one agent's output, with every formula and source. */
export function Breakdown({
  result,
  rows,
  taxes,
  budgets,
}: {
  result: PipelineResult;
  rows: Row[];
  taxes: TaxResult[];
  budgets: CityBudget[];
}) {
  const ids = result.offer_ids.filter((i) => result.parsed_offers[i]);
  const [offer, setOffer] = useState<OfferId>(ids[0]);
  const [tab, setTab] = useState<TabKey>("money");
  const p = result.parsed_offers[offer];
  return (
    <Card
      title="Breakdown"
      description="Pick an offer and a topic. Each tab is one agent's work, with the formula and source for every number."
    >
      <Segmented
        label="Offer to show"
        value={offer}
        onChange={setOffer}
        options={ids.map((i) => ({
          key: i,
          label: `${result.parsed_offers[i].label} · ${result.parsed_offers[i].location.metro_name ?? "city not matched"}`,
        }))}
      />
      <div className="mt-4">
        <Tabs label="Breakdown topic" items={TABS} value={tab} onChange={setTab}>
          {tab === "money" && (
            <MoneyTab
              rows={rows}
              tax={taxes.find((t) => t.offer_id === offer)}
              budget={budgets.find((b) => b.offer_id === offer)}
            />
          )}
          {tab === "market" && <MarketTab m={result.market_benchmarks?.results.find((m) => m.offer_id === offer)} />}
          {tab === "lifestyle" && (
            <LifestyleTab l={result.lifestyle_scores?.results.find((l) => l.offer_id === offer)} />
          )}
          {tab === "terms" && p && <OfferTermsTab p={p} />}
        </Tabs>
      </div>
    </Card>
  );
}
