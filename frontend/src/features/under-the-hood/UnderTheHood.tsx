import { useState } from "react";
import type { AgentBase, PipelineResult } from "../../lib/types";
import { useAgents } from "../../lib/useAgents";
import { Button, Card, Skeleton } from "../../components/ui";
import { AgentDetail } from "./AgentDetail";
import { DistinctnessMatrix } from "./DistinctnessMatrix";
import { SourcesList } from "./SourcesList";

/** The agent's outputs in this run (one per offer for the parser). */
function outputsOf(result: PipelineResult, key: string): AgentBase[] {
  const one: Record<string, AgentBase | null> = {
    paycheck: result.paychecks,
    cost_of_living: result.city_budgets,
    market: result.market_benchmarks,
    lifestyle: result.lifestyle_scores,
    decision_strategist: result.decision,
    negotiation_coach: result.negotiation,
  };
  if (key === "offer_parser") return Object.values(result.parsed_offers);
  const o = one[key];
  return o ? [o] : [];
}

/** 6. Under the hood (collapsed): contracts, handoffs, the distinctness matrix and sources. */
export default function UnderTheHood({ result }: { result: PipelineResult }) {
  const [open, setOpen] = useState(false);
  const { info } = useAgents();
  const names = Object.fromEntries((info?.agents ?? []).map((a) => [a.key, a.name])) as Record<string, string>;
  names.user = "You";
  names.orchestrator = "Orchestrator";
  return (
    <Card
      title="Under the hood"
      description={`Seven agents in four stages, ${result.total_elapsed_ms.toLocaleString()} ms in total. Each has one job, its own data, and a contract the code enforces.`}
      action={
        <Button onClick={() => setOpen(!open)} aria-expanded={open}>
          {open ? "Hide details" : "Show details"}
        </Button>
      }
    >
      {open &&
        (!info ? (
          <Skeleton className="h-40 w-full" />
        ) : (
          <div className="space-y-8">
            <ol className="space-y-6">
              {Object.entries(info.stages).map(([n, title]) => (
                <li key={n}>
                  <p className="mb-2 text-sm font-semibold text-gray-700">
                    Stage {n} · {title}
                  </p>
                  <div className="space-y-2">
                    {info.agents
                      .filter((a) => a.stage === Number(n))
                      .map((c) => (
                        <AgentDetail
                          key={c.key}
                          c={c}
                          names={names}
                          outputs={outputsOf(result, c.key)}
                          failed={result.degraded_agents.includes(c.key)}
                          received={result.handoffs.filter(
                            (h) => h.to_agent === c.key && (h.offer_id === null || h.offer_id === result.offer_ids[0]),
                          )}
                        />
                      ))}
                  </div>
                </li>
              ))}
            </ol>
            <section>
              <h3 className="text-base font-bold text-navy">Distinctness matrix</h3>
              <p className="mb-4 mt-1 text-sm text-gray-600">
                Every data source and every piece of shared state belongs to exactly one agent.
              </p>
              <DistinctnessMatrix info={info} />
            </section>
            <section>
              <h3 className="mb-4 text-base font-bold text-navy">Sources and assumptions</h3>
              <SourcesList names={names} llmMode={result.llm_mode} />
            </section>
          </div>
        ))}
    </Card>
  );
}
