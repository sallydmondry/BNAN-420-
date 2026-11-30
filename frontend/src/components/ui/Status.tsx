import { AlertTriangle, CheckCircle2, Circle, CircleSlash, Info, Loader2 } from "lucide-react";

export type StatusKind = "waiting" | "running" | "done" | "failed" | "skipped" | "warn" | "info";

const MAP: Record<StatusKind, { Icon: typeof Circle; cls: string; text: string }> = {
  waiting: { Icon: Circle, cls: "text-gray-600", text: "Waiting" },
  running: { Icon: Loader2, cls: "text-arroyo", text: "Running" },
  done: { Icon: CheckCircle2, cls: "text-navy", text: "Done" },
  failed: { Icon: AlertTriangle, cls: "text-red", text: "Didn't finish" },
  skipped: { Icon: CircleSlash, cls: "text-gray-600", text: "Skipped" },
  warn: { Icon: AlertTriangle, cls: "text-red", text: "Check this" },
  info: { Icon: Info, cls: "text-azurite", text: "Note" },
};

/** Status is always icon + label + color. */
export function Status({ kind, label }: { kind: StatusKind; label?: string }) {
  const { Icon, cls, text } = MAP[kind];
  return (
    <span className={`inline-flex items-start gap-1 text-xs font-semibold ${cls}`}>
      <Icon aria-hidden className={`mt-px h-4 w-4 shrink-0 ${kind === "running" ? "animate-spin" : ""}`} />
      <span>{label ?? text}</span>
    </span>
  );
}
