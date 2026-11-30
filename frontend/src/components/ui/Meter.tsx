import { offerBg } from "./offerClasses";
import type { OfferId } from "../../lib/tokens";

/** 0–100 bar. Colored by offer when given, else Arroyo Blue. The number is always shown next to it. */
export function Meter({ value, offer, label }: { value: number | null; offer?: OfferId; label: string }) {
  const w = value === null ? 0 : Math.max(0, Math.min(100, value));
  return (
    <div
      className="h-2 w-full rounded-full bg-gray-200"
      role="meter"
      aria-label={label}
      aria-valuenow={value ?? undefined}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div className={`h-2 rounded-full ${offer ? offerBg(offer) : "bg-arroyo"}`} style={{ width: `${w}%` }} />
    </div>
  );
}
