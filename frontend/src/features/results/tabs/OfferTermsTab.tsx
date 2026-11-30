import { Quote } from "lucide-react";
import type { Extracted, ParserOut } from "../../../lib/types";
import { NOT_STATED, usd } from "../../../lib/format";
import { Chip, Status } from "../../../components/ui";

const STATUS: Record<Extracted<unknown>["status"], { tone: "blue" | "arroyo" | "neutral"; text: string }> = {
  stated: { tone: "blue", text: "Stated" },
  derived: { tone: "arroyo", text: "Derived" },
  user_entered: { tone: "neutral", text: "You entered" },
  not_stated: { tone: "neutral", text: "Not stated" },
};
const READ_VIA: Record<string, string> = {
  pdf_text: "PDF text",
  ocr: "offline OCR",
  text: "text",
  form: "the form you filled in",
};

/** Offer Parser output: every term, its status, and the quote it came from. */
export function OfferTermsTab({ p }: { p: ParserOut }) {
  const f = p.fields;
  const rows: [string, Extracted<unknown>, (v: never) => string][] = [
    ["Company", f.company, String],
    ["Job title", f.job_title, String],
    ["Office city", f.office_city, String],
    ["State", f.office_state, String],
    ["Base salary", f.base_salary, usd as never],
    ["Signing bonus", f.signing_bonus, usd as never],
    ["Bonus target", f.bonus_target_pct, ((v: number) => `${v}% of base`) as never],
    ["Bonus amount", f.bonus_target_amount, usd as never],
    ["401(k) employer money", f.match_401k, ((v: { description: string }) => v.description) as never],
    ["Employer HSA", f.hsa_employer_annual, ((v: number) => `${usd(v)} / year`) as never],
    ["Health premium", f.health_premium_monthly, ((v: number) => `${usd(v)} / month`) as never],
    ["Paid time off", f.pto_days, ((v: number) => `${v} days`) as never],
    ["Relocation", f.relocation, usd as never],
    [
      "Equity",
      f.equity,
      ((v: { value_usd: number | null; vesting_years: number | null }) =>
        `${usd(v.value_usd)}${v.vesting_years ? ` over ${v.vesting_years} years` : ""}`) as never,
    ],
    ["Start date", f.start_date, String],
    ["Work arrangement", f.work_arrangement, String],
  ];
  return (
    <div>
      <p className="mb-4 text-sm text-gray-600">
        Read from {READ_VIA[p.text_source] ?? p.text_source} · found {p.fields_found} of {p.fields_total} key terms ·
        metro: <b className="text-navy">{p.location.metro_name ?? "not matched"}</b>
        {p.location.basis === "remote_residence" && " (your remote home base)"}
      </p>
      {p.warnings.map((w) => (
        <p key={w} className="mb-2">
          <Status kind="warn" label={w} />
        </p>
      ))}
      <dl className="divide-y divide-gray-100">
        {rows.map(([label, field, fmt]) => {
          const unlimited = label === "Paid time off" && f.pto_unlimited;
          const known = unlimited || (field.value !== null && field.status !== "not_stated");
          const st = unlimited ? STATUS.stated : STATUS[field.status];
          return (
            <div key={label} className="grid gap-1 py-2 sm:grid-cols-[12rem_1fr_auto] sm:items-start">
              <dt className="text-sm font-medium text-gray-700">{label}</dt>
              <dd>
                <span className={`text-sm ${known ? "font-semibold text-gray-900" : "italic text-gray-600"}`}>
                  {unlimited
                    ? "Unlimited / flexible"
                    : known
                      ? (fmt as (v: unknown) => string)(field.value)
                      : NOT_STATED}
                </span>
                {field.evidence && (
                  <p className="mt-1 flex gap-1 text-xs italic text-gray-600">
                    <Quote className="h-3 w-3 shrink-0" aria-hidden />
                    {field.evidence}
                  </p>
                )}
                {field.note && <p className="mt-1 text-xs text-gray-600">{field.note}</p>}
              </dd>
              {known && (
                <dd>
                  <Chip tone={st.tone}>{st.text}</Chip>
                </dd>
              )}
            </div>
          );
        })}
      </dl>
    </div>
  );
}
