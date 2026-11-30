import { ArrowLeft, Printer } from "lucide-react";
import type { PipelineResult } from "../../lib/types";
import { Button, Card, Status } from "../../components/ui";
import UnderTheHood from "../under-the-hood/UnderTheHood";
import { Breakdown } from "./Breakdown";
import { NegotiationPanel } from "./NegotiationPanel";
import { Scorecard } from "./Scorecard";
import { VerdictBanner } from "./VerdictBanner";
import { WhatIfPanel } from "./WhatIfPanel";
import { useWhatIf } from "./useWhatIf";

/** Results page, top to bottom: verdict, scorecard, breakdown, what-if, negotiation, under the hood. */
export default function ResultsView({ result, onRestart }: { result: PipelineResult; onRestart: () => void }) {
  const w = useWhatIf(result);
  const d = w.decision;
  if (!d) {
    return (
      <Card
        title="We couldn't finish this comparison"
        description={result.errors.join(" ") || "None of the offers could be read."}
      >
        {Object.values(result.parsed_offers)
          .flatMap((p) => p.warnings)
          .map((x) => (
            <p key={x} className="mt-2">
              <Status kind="warn" label={x} />
            </p>
          ))}
        <Button variant="primary" className="mt-4" onClick={onRestart} icon={<ArrowLeft className="h-4 w-4" />}>
          Try again
        </Button>
      </Card>
    );
  }
  const rows = [...d.scorecard].sort((a, b) => (a.rank ?? 9) - (b.rank ?? 9));
  return (
    <div className="min-w-0 space-y-6">
      <div className="no-print flex flex-wrap items-center justify-between gap-2">
        <Button variant="ghost" onClick={onRestart} icon={<ArrowLeft className="h-4 w-4" />}>
          Compare different offers
        </Button>
        <Button variant="ghost" onClick={() => window.print()} icon={<Printer className="h-4 w-4" />}>
          Save as PDF
        </Button>
      </div>
      <VerdictBanner d={d} whatIf={w.active} degraded={result.degraded_agents} />
      <Scorecard d={d} />
      <Breakdown result={result} rows={rows} taxes={w.paychecks?.results ?? []} budgets={w.budgets?.budgets ?? []} />
      <div className="no-print">
        <WhatIfPanel
          profile={w.profile}
          base={w.base}
          sensitivity={d.sensitivity}
          active={w.active}
          error={w.error}
          set={w.set}
          reset={w.reset}
        />
      </div>
      {result.negotiation && <NegotiationPanel n={result.negotiation} result={result} />}
      <UnderTheHood result={result} />
    </div>
  );
}
