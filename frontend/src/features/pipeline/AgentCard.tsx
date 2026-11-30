import type { AgentContract, OfferId } from "../../lib/types";
import { OfferDot, Skeleton, Status } from "../../components/ui";
import type { AgentRun } from "./agentStates";

/** One agent in the live pipeline: number, name, mission (from its contract), status. */
export function AgentCard({
  contract,
  run,
  offers,
}: {
  contract: AgentContract | undefined;
  run: AgentRun;
  offers?: OfferId[];
}) {
  const active = run.state === "running";
  return (
    <div
      className={`flex h-full flex-col rounded-card border bg-white p-4 shadow-card ${active ? "border-arroyo" : "border-gray-200"}`}
    >
      <div className="flex items-start justify-between gap-2">
        <p className="font-semibold text-navy">
          {contract ? `${contract.number}. ${contract.name}` : <Skeleton className="h-5 w-40" />}
        </p>
        <Status kind={run.state} label={run.state === "done" && run.ms !== null ? `Done · ${run.ms} ms` : undefined} />
      </div>
      <p className="mt-1 text-sm text-gray-700">{contract?.mission ?? <Skeleton className="h-4 w-full" />}</p>
      {run.summary && run.state !== "running" && <p className="mt-2 text-xs font-medium text-azurite">{run.summary}</p>}
      {offers && offers.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-4">
          {offers.map((o) => (
            <span key={o} className="inline-flex items-center gap-1">
              <OfferDot id={o} />
              <Status kind={run.perOffer[o] ?? "waiting"} label={`Offer ${o}`} />
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
