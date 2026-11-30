import type { ReactNode } from "react";

/** Text input with a label. */
export function TextField({
  label,
  value,
  onChange,
  placeholder,
  wide,
  maxLength = 120,
}: {
  label: ReactNode;
  value?: string | null;
  onChange: (v: string) => void;
  placeholder?: string;
  wide?: boolean;
  maxLength?: number;
}) {
  return (
    <label className={`block ${wide ? "col-span-2" : ""}`}>
      <span className="field-label">{label}</span>
      <input
        className="input"
        value={value ?? ""}
        placeholder={placeholder}
        maxLength={maxLength}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}

/** Number input with a label (blank = not stated). */
export function NumberField({
  label,
  value,
  onChange,
  hint,
  placeholder,
}: {
  label: ReactNode;
  value?: number | null;
  onChange: (v: string) => void;
  hint?: string;
  placeholder?: string;
}) {
  return (
    <label className="block">
      <span className="field-label">{label}</span>
      <input
        className="input"
        type="number"
        min={0}
        inputMode="decimal"
        value={value ?? ""}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
      />
      {hint && <span className="text-xs text-gray-600">{hint}</span>}
    </label>
  );
}

/** Select with a label. */
export function SelectField({
  label,
  value,
  onChange,
  children,
  wide,
}: {
  label: ReactNode;
  value: string;
  onChange: (v: string) => void;
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <label className={`block ${wide ? "col-span-2" : ""}`}>
      <span className="field-label">{label}</span>
      <select className="input" value={value} onChange={(e) => onChange(e.target.value)}>
        {children}
      </select>
    </label>
  );
}
