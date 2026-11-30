import { useEffect, useState } from "react";
import { Copy, FileDown, FileText } from "lucide-react";
import { exportEmail } from "../../lib/api";
import type { NegotiationOut, OfferId, PipelineResult } from "../../lib/types";
import { Button, Card, OfferDot, useToast } from "../../components/ui";

/** 5. Negotiation Coach output: talking points, an editable email (copy / DOCX / PDF), recruiter questions. */
export function NegotiationPanel({ n, result }: { n: NegotiationOut; result: PipelineResult }) {
  const toast = useToast();
  const email = n.email;
  const [body, setBody] = useState(email.body);
  useEffect(() => setBody(email.body), [email.body]);
  const label = email.offer_id ? (result.parsed_offers[email.offer_id]?.label ?? "the top offer") : null;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(`Subject: ${email.subject}\n\n${body}`);
      toast("Email copied");
    } catch {
      toast("Your browser blocked copying. Select the text instead.", "warn");
    }
  };
  const download = (fmt: "docx" | "pdf") =>
    exportEmail(fmt, email.subject, body)
      .then(() => toast(`${fmt.toUpperCase()} downloaded`))
      .catch((e: Error) => toast(e.message, "warn"));

  return (
    <Card
      agent="Negotiation Coach"
      title="Negotiate"
      description={
        label
          ? `A draft for ${label}, the Decision Strategist's choice. Edit it before you send it.`
          : "No offer was chosen, so there's no email to draft."
      }
      action={
        email.body ? (
          <Button variant="primary" size="sm" onClick={copy} icon={<Copy className="h-4 w-4" />}>
            Copy email
          </Button>
        ) : undefined
      }
    >
      <div className="grid gap-8 lg:grid-cols-[3fr_2fr]">
        <div className="min-w-0">
          {n.talking_points.length > 0 && (
            <ul className="mb-4 list-disc pl-6 text-sm text-gray-700">
              {n.talking_points.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          )}
          {email.body && (
            <>
              <p className="text-sm">
                <span className="font-semibold text-gray-700">Subject:</span> {email.subject}
              </p>
              <textarea
                className="input mt-2 h-64 text-sm leading-relaxed"
                value={body}
                onChange={(e) => setBody(e.target.value)}
                aria-label="Negotiation email"
              />
              <div className="mt-2 flex flex-wrap gap-2">
                <Button size="sm" onClick={() => download("docx")} icon={<FileText className="h-4 w-4" />}>
                  Download DOCX
                </Button>
                <Button size="sm" onClick={() => download("pdf")} icon={<FileDown className="h-4 w-4" />}>
                  Download PDF
                </Button>
              </div>
              {email.evidence.length > 0 && (
                <div className="mt-4">
                  <p className="field-label">Evidence used</p>
                  <ul className="list-disc pl-6 text-xs text-gray-700">
                    {email.evidence.map((e) => (
                      <li key={e}>{e}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </div>
        <div>
          <h3 className="text-base font-bold text-navy">Questions to ask each recruiter</h3>
          <p className="mt-1 text-xs text-gray-600">Based on what each letter didn't say.</p>
          <div className="mt-4 space-y-4">
            {Object.entries(n.recruiter_questions).map(([id, qs]) => (
              <div key={id}>
                <p className="flex items-center gap-2 text-sm font-semibold text-navy">
                  <OfferDot id={id as OfferId} /> {result.parsed_offers[id]?.label} —{" "}
                  {result.parsed_offers[id]?.fields.company.value ?? "company not stated"}
                </p>
                <ul className="mt-1 list-disc pl-6 text-sm text-gray-700">
                  {qs.map((q) => (
                    <li key={q}>{q}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}
