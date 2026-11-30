import type { OfferDraft, OfferId } from "../../lib/types";

export const ACCEPT = ".pdf,.png,.jpg,.jpeg,.webp,.docx,.txt,.eml,.md";

/** An empty offer slot. */
export function newDraft(id: OfferId): OfferDraft {
  return { offer_id: id, label: `Offer ${id}`, source: "file", file: null, text: "", form: {}, reviews: "" };
}

/** UX hint only: the server validates every request. */
export function isReady(o: OfferDraft): boolean {
  if (o.source === "file") return !!o.file;
  if (o.source === "text") return o.text.trim().length > 40;
  return !!(o.form.base_salary || o.form.hourly_rate) && !!o.form.office_city;
}
