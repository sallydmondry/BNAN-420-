import { useEffect, useState } from "react";
import { getAgents } from "./api";
import type { AgentContract, AgentsInfo } from "./types";

let cache: AgentsInfo | null = null;

/** Agent contracts from the API (so the UI always shows the missions the code enforces). Cached per page load. */
export function useAgents(): { info: AgentsInfo | null; byKey: Record<string, AgentContract> } {
  const [info, setInfo] = useState<AgentsInfo | null>(cache);
  useEffect(() => {
    if (cache) return;
    getAgents()
      .then((a) => {
        cache = a;
        setInfo(a);
      })
      .catch(() => setInfo(null));
  }, []);
  const byKey: Record<string, AgentContract> = {};
  for (const a of info?.agents ?? []) byKey[a.key] = a;
  return { info, byKey };
}
