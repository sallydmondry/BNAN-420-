import type { OfferId } from "../../lib/tokens";

// Full class names are spelled out so Tailwind can see them at build time.
const BG: Record<OfferId, string> = { A: "bg-offer-A", B: "bg-offer-B", C: "bg-offer-C" };
const BORDER: Record<OfferId, string> = { A: "border-offer-A", B: "border-offer-B", C: "border-offer-C" };
const TEXT: Record<OfferId, string> = { A: "text-offer-A", B: "text-offer-B", C: "text-offer-C" };

/** Background class in the offer's series color. */
export const offerBg = (id: OfferId) => BG[id];
/** Border class in the offer's series color. */
export const offerBorder = (id: OfferId) => BORDER[id];
/** Text class in the offer's series color. */
export const offerText = (id: OfferId) => TEXT[id];
