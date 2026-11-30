import type { OfferId, ProgressEvent } from "../../lib/types";

export type RunState = "waiting" | "running" | "done" | "failed";
export interface AgentRun {
  state: RunState;
  summary: string;
  ms: number | null;
  perOffer: Partial<Record<OfferId, RunState>>;
}

/** Fold the progress events into one status per agent (per-offer for the parser). Presentation only. */
export function agentStates(events: ProgressEvent[], keys: string[]): Record<string, AgentRun> {
  const st: Record<string, AgentRun> = {};
  for (const k of keys) st[k] = { state: "waiting", summary: "", ms: null, perOffer: {} };
  for (const e of events) {
    if (!e.agent || !st[e.agent]) continue;
    const s = st[e.agent];
    const next: RunState =
      e.type === "agent_started"
        ? "running"
        : e.type === "agent_finished"
          ? "done"
          : e.type === "agent_failed"
            ? "failed"
            : s.state;
    if (e.offer_id) {
      s.perOffer[e.offer_id] = next;
      const vals = Object.values(s.perOffer);
      s.state = vals.includes("running") ? "running" : vals.includes("failed") ? "failed" : "done";
    } else {
      s.state = next;
    }
    if (e.type !== "agent_started") s.summary = e.summary;
    if (e.elapsed_ms !== null && e.elapsed_ms !== undefined) s.ms = Math.max(s.ms ?? 0, e.elapsed_ms);
  }
  return st;
}
