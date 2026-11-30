import type {
  AgentsInfo,
  OfferDraft,
  PipelineResult,
  Profile,
  ProgressEvent,
  RecalcContext,
  RecalcResponse,
  Sample,
  SourceTable,
} from "./types";

async function asJson<T>(r: Response): Promise<T> {
  if (!r.ok) {
    let msg = `Request failed (${r.status})`;
    try {
      const j = (await r.json()) as { detail?: unknown };
      if (typeof j.detail === "string") msg = j.detail;
    } catch {
      /* body was not JSON; keep the status message */
    }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export const getSamples = () => fetch("/api/samples").then((r) => asJson<Sample[]>(r));
export const getAgents = () => fetch("/api/agents").then((r) => asJson<AgentsInfo>(r));
export const getSources = () =>
  fetch("/api/sources").then((r) => asJson<{ built?: string; tables: Record<string, SourceTable> }>(r));

function cleanForm(f: object): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(f)) {
    if (v !== "" && v !== undefined && v !== null && !(typeof v === "number" && Number.isNaN(v))) out[k] = v;
  }
  return out;
}

/** Start a comparison. Files go as multipart parts; everything else in a JSON `payload` part. */
export async function startCompare(profile: Profile, offers: OfferDraft[], sampleId?: string): Promise<string> {
  const fd = new FormData();
  const payload = sampleId
    ? { sample_id: sampleId, profile }
    : {
        profile,
        offers: offers.map((o) => ({
          offer_id: o.offer_id,
          label: o.label,
          source: o.source,
          text: o.source === "text" ? o.text : undefined,
          // For uploads/pastes, the form carries optional corrections ("Add or correct details").
          form: o.source === "form" || Object.keys(cleanForm(o.form)).length ? cleanForm(o.form) : undefined,
          pasted_reviews: o.reviews.trim() || undefined,
        })),
      };
  fd.append("payload", JSON.stringify(payload));
  if (!sampleId)
    for (const o of offers) if (o.source === "file" && o.file) fd.append(`file_${o.offer_id}`, o.file, o.file.name);
  const r = await fetch("/api/compare", { method: "POST", body: fd });
  return (await asJson<{ run_id: string }>(r)).run_id;
}

/** Follow a run over SSE; falls back to polling if EventSource fails. Returns a stop function. */
export function followRun(
  runId: string,
  onEvent: (e: ProgressEvent) => void,
  onResult: (r: PipelineResult) => void,
  onError: (m: string) => void,
): () => void {
  let closed = false;
  const es = new EventSource(`/api/compare/${runId}/events`);
  es.addEventListener("progress", (m) => onEvent(JSON.parse((m as MessageEvent<string>).data) as ProgressEvent));
  es.addEventListener("result", (m) => {
    closed = true;
    es.close();
    onResult(JSON.parse((m as MessageEvent<string>).data) as PipelineResult);
  });
  es.addEventListener("failed", (m) => {
    closed = true;
    es.close();
    onError((JSON.parse((m as MessageEvent<string>).data) as { error?: string }).error || "Run failed");
  });
  es.onerror = () => {
    if (closed) return;
    es.close();
    const poll = async () => {
      if (closed) return;
      try {
        const r = await fetch(`/api/compare/${runId}/result`);
        if (r.status === 202) {
          setTimeout(poll, 800);
          return;
        }
        closed = true;
        onResult(await asJson<PipelineResult>(r));
      } catch (e) {
        closed = true;
        onError((e as Error).message);
      }
    };
    void poll();
  };
  return () => {
    closed = true;
    es.close();
  };
}

export const recalculate = (context: RecalcContext, overrides: Record<string, unknown>) =>
  fetch("/api/recalculate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ context, overrides }),
  }).then((r) => asJson<RecalcResponse>(r));

/** Download the (edited) negotiation email as DOCX or PDF. Formatting only; nothing is stored on the server. */
export async function exportEmail(format: "docx" | "pdf", subject: string, body: string): Promise<void> {
  const r = await fetch(`/api/export/email.${format}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ subject, body }),
  });
  if (!r.ok) throw new Error(`Couldn't create the ${format.toUpperCase()} file.`);
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = `negotiation-email.${format}`;
  a.click();
  URL.revokeObjectURL(url);
}
