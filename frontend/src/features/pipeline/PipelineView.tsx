import { useEffect } from "react";
import { ArrowRight } from "lucide-react";
import type { OfferId, ProgressEvent } from "../../lib/types";
import { useAgents } from "../../lib/useAgents";
import { Button } from "../../components/ui";
import { AgentCard } from "./AgentCard";
import { agentStates } from "./agentStates";

const STAGE_NOTE: Record<number, string> = {
  1: "One Offer Parser per offer, in parallel",
  2: "Four independent agents, in parallel",
  3: "Combines every agent's output",
  4: "Acts on the decision",
};
const AUTO_ADVANCE_MS = 3000;

/** Live view of the 4-stage pipeline. Stays on screen when finished until the user continues (or 3 s pass). */
export default function PipelineView({
  events,
  finished,
  onContinue,
}: {
  events: ProgressEvent[];
  finished: boolean;
  onContinue: () => void;
}) {
  const { info, byKey } = useAgents();
  const keys = info?.agents.map((a) => a.key) ?? [];
  const st = agentStates(events, keys);
  const offers = (events.find((e) => e.type === "pipeline_started")?.data?.offers as OfferId[] | undefined) ?? [];
  const stages = info
    ? Object.entries(info.stages).map(([n, t]) => ({
        n: Number(n),
        title: t,
        agents: info.agents.filter((a) => a.stage === Number(n)),
      }))
    : [];

  useEffect(() => {
    if (!finished) return;
    const t = window.setTimeout(onContinue, AUTO_ADVANCE_MS);
    return () => window.clearTimeout(t);
  }, [finished, onContinue]);

  return (
    <div className="mx-auto max-w-4xl">
      <div className="text-center" aria-live="polite">
        <h1 className="text-2xl font-extrabold text-navy sm:text-3xl">
          {finished ? "All seven agents are done" : "Seven agents are working on your offers"}
        </h1>
        <p className="mt-2 text-gray-600">
          Each one has a single job and sees only the data its contract allows. Nothing you upload is saved.
        </p>
        {finished && (
          <Button
            variant="primary"
            size="lg"
            className="mt-4"
            onClick={onContinue}
            icon={<ArrowRight className="h-5 w-5" />}
            iconAfter
          >
            See your results
          </Button>
        )}
      </div>
      <ol className="mt-8 space-y-6">
        {stages.map((s) => {
          const agents = s.agents;
          return (
            <li key={s.n}>
              <p className="mb-2 text-sm font-semibold text-gray-700">
                Stage {s.n} · {s.title} <span className="font-normal text-gray-600">— {STAGE_NOTE[s.n]}</span>
              </p>
              <div className={`grid gap-4 ${agents.length > 1 ? "sm:grid-cols-2" : ""}`}>
                {agents.map((a) => (
                  <AgentCard
                    key={a.key}
                    contract={byKey[a.key]}
                    run={st[a.key]}
                    offers={a.stage === 1 ? offers : undefined}
                  />
                ))}
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
