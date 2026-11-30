import type { ReactNode } from "react";

/** A small set of mutually exclusive choices, exposed as pressed toggle buttons. */
export function Segmented<K extends string>({
  options,
  value,
  onChange,
  label,
  size = "md",
}: {
  options: { key: K; label: ReactNode; icon?: ReactNode }[];
  value: K;
  onChange: (k: K) => void;
  label: string;
  size?: "sm" | "md";
}) {
  return (
    <div role="group" aria-label={label} className="inline-flex flex-wrap gap-1 rounded-control bg-gray-100 p-1">
      {options.map((o) => {
        const on = o.key === value;
        return (
          <button
            key={o.key}
            type="button"
            aria-pressed={on}
            onClick={() => onChange(o.key)}
            className={`inline-flex items-center gap-1 rounded-control font-semibold ${size === "sm" ? "px-2 py-1 text-xs" : "px-3 py-1 text-sm"} ${on ? "bg-white text-navy shadow-card" : "text-gray-600 hover:text-navy"}`}
          >
            {o.icon}
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
