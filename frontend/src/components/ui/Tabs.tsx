import { useId, useRef, type KeyboardEvent, type ReactNode } from "react";

export interface TabItem<K extends string> {
  key: K;
  label: ReactNode;
  /** Small line under the label, e.g. the agent that produced the tab. */
  sublabel?: ReactNode;
}

/** Accessible tabs: roving focus, arrow/Home/End keys, tabpanel wired with aria-controls. */
export function Tabs<K extends string>({
  items,
  value,
  onChange,
  children,
  label,
}: {
  items: TabItem<K>[];
  value: K;
  onChange: (k: K) => void;
  children: ReactNode;
  label: string;
}) {
  const id = useId();
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const move = (e: KeyboardEvent, i: number) => {
    const n = items.length;
    const next =
      e.key === "ArrowRight"
        ? (i + 1) % n
        : e.key === "ArrowLeft"
          ? (i - 1 + n) % n
          : e.key === "Home"
            ? 0
            : e.key === "End"
              ? n - 1
              : -1;
    if (next < 0) return;
    e.preventDefault();
    onChange(items[next].key);
    refs.current[next]?.focus();
  };
  return (
    <div>
      <div role="tablist" aria-label={label} className="relative flex gap-1 overflow-x-auto border-b border-gray-200">
        {items.map((t, i) => {
          const on = t.key === value;
          return (
            <button
              key={t.key}
              ref={(el) => {
                refs.current[i] = el;
              }}
              role="tab"
              id={`${id}-tab-${t.key}`}
              aria-selected={on}
              aria-controls={`${id}-panel`}
              tabIndex={on ? 0 : -1}
              onClick={() => onChange(t.key)}
              onKeyDown={(e) => move(e, i)}
              className={`shrink-0 border-b-2 px-4 py-2 text-left ${on ? "border-arroyo text-navy" : "border-transparent text-gray-600 hover:text-navy"}`}
            >
              <span className="block text-sm font-semibold">{t.label}</span>
              {t.sublabel && <span className="block text-xs text-gray-600">{t.sublabel}</span>}
            </button>
          );
        })}
      </div>
      <div
        role="tabpanel"
        id={`${id}-panel`}
        aria-labelledby={`${id}-tab-${value}`}
        tabIndex={0}
        className="pt-6 focus-visible:outline-none"
      >
        {children}
      </div>
    </div>
  );
}
