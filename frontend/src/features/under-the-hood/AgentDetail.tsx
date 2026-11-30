import { useState } from "react";
import { ArrowRight, Cpu, Sparkles } from "lucide-react";
import type { AgentBase, AgentContract, Handoff } from "../../lib/types";
import { Button, Chip, Status } from "../../components/ui";

function List({ title, items, mono }: { title: string; items: string[]; mono?: boolean }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wide text-gray-600">{title}</p>
      <ul className="mt-1 space-y-1 text-sm text-gray-800">
        {items.length ? (
          items.map((x) => (
            <li key={x} className={mono ? "break-all font-mono text-xs" : ""}>
              {x}
            </li>
          ))
        ) : (
          <li className="text-gray-600">None</li>
        )}
      </ul>
    </div>
  );
}

/** One agent's contract, output, log and the exact handoffs it received and passed on. */
export function AgentDetail({
  c,
  outputs,
  failed,
  received,
  names,
}: {
  c: AgentContract;
  outputs: AgentBase[];
  failed: boolean;
  received: Handoff[];
  names: Record<string, string>;
}) {
  const [open, setOpen] = useState(false);
  const engine = outputs.some((o) => o.engine === "claude") ? "claude" : "local";
  const conf = outputs.length ? outputs.reduce((s, o) => s + o.confidence, 0) / outputs.length : null;
  const ms = outputs.length ? Math.max(...outputs.map((o) => o.elapsed_ms)) : null;
  const byFrom = new Map<string, Set<string>>();
  for (const h of received) {
    const s = byFrom.get(h.from_agent) ?? new Set<string>();
    h.fields.forEach((f) => s.add(f));
    byFrom.set(h.from_agent, s);
  }
  return (
    <div className="rounded-card border border-gray-200 bg-white p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-semibold text-navy">
            {c.number}. {c.name}
          </p>
          <p className="text-sm text-gray-700">{c.mission}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Status kind={failed ? "failed" : outputs.length ? "done" : "skipped"} />
          {outputs.length > 0 && (
            <>
              <Chip
                tone={engine === "claude" ? "arroyo" : "blue"}
                icon={
                  engine === "claude" ? (
                    <Sparkles className="h-3 w-3" aria-hidden />
                  ) : (
                    <Cpu className="h-3 w-3" aria-hidden />
                  )
                }
              >
                {engine === "claude" ? "Claude" : "Local engine"}
              </Chip>
              <Chip>{Math.round((conf ?? 0) * 100)}% confidence</Chip>
              <Chip>{ms} ms</Chip>
            </>
          )}
        </div>
      </div>
      {outputs.map(
        (o, i) =>
          o.summary && (
            <p key={i} className="mt-2 text-sm font-medium text-azurite">
              {o.summary}
            </p>
          ),
      )}
      <Button variant="ghost" size="sm" className="mt-2" onClick={() => setOpen(!open)} aria-expanded={open}>
        {open ? "Hide contract and log" : "Show contract and log"}
      </Button>
      {open && (
        <div className="mt-4 space-y-6">
          <div className="grid gap-4 md:grid-cols-2">
            <List title="Reads (its read-only view)" items={c.reads} mono />
            <List title="Writes (owns)" items={c.writes} mono />
            <List title="Exclusive data sources" items={c.data_sources} />
            <List title="Must NOT" items={c.must_not} />
            <List title="Decision it owns" items={[c.owns_decision]} />
            <List title="Uses the LLM for" items={[c.uses_llm_for]} />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-600">Handoffs</p>
            <ul className="mt-1 space-y-2 text-sm">
              {[...byFrom.entries()].map(([from, fields]) => (
                <li key={from} className="flex flex-wrap items-center gap-2">
                  <Chip>{names[from] ?? from}</Chip>
                  <ArrowRight className="h-4 w-4 text-gray-600" aria-label="to" />
                  <Chip tone="blue">{c.name}</Chip>
                  <span className="break-all font-mono text-xs text-gray-700">{[...fields].join(", ")}</span>
                </li>
              ))}
              {c.hands_to.length > 0 && (
                <li className="flex flex-wrap items-center gap-2">
                  <Chip tone="blue">{c.name}</Chip>
                  <ArrowRight className="h-4 w-4 text-gray-600" aria-label="to" />
                  {c.hands_to.map((k) => (
                    <Chip key={k}>{names[k] ?? k}</Chip>
                  ))}
                  <span className="font-mono text-xs text-gray-700">{c.writes.join(", ")}</span>
                </li>
              )}
            </ul>
          </div>
          {outputs.map((o, i) => (
            <div key={i}>
              <p className="text-xs font-semibold uppercase tracking-wide text-gray-600">
                What it did{outputs.length > 1 ? ` (offer ${String.fromCharCode(65 + i)})` : ""}
              </p>
              <ol className="mt-1 list-decimal space-y-1 pl-6 text-sm text-gray-700">
                {o.log.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ol>
              {o.warnings.map((w) => (
                <p key={w} className="mt-1">
                  <Status kind="warn" label={w} />
                </p>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
