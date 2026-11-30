import type { OfferId } from "../../lib/tokens";
import { offerBg } from "./offerClasses";

/** Small colored dot for an offer (decorative; always paired with a text label). */
export function OfferDot({ id }: { id: OfferId }) {
  return <span aria-hidden className={`inline-block h-2 w-2 shrink-0 rounded-full ${offerBg(id)}`} />;
}

/** Offer label in its series color. */
export function OfferTag({ id, label }: { id: OfferId; label?: string }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-1 text-xs font-semibold text-white ${offerBg(id)}`}>
      {label ?? `Offer ${id}`}
    </span>
  );
}
