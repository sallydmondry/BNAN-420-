import type { ReactNode } from "react";

/** A labeled number tile. */
export function Stat({ label, value, note }: { label: ReactNode; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="rounded-card bg-gray-50 px-4 py-2">
      <p className="text-xs font-medium text-gray-600">{label}</p>
      <p className="text-lg font-bold tabular-nums text-navy">{value}</p>
      {note && <p className="text-xs text-gray-600">{note}</p>}
    </div>
  );
}
