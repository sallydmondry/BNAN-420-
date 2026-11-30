import { useCallback, useState, type ReactNode } from "react";
import { Status, type StatusKind } from "./Status";
import { ToastContext } from "./useToast";

interface ToastMsg {
  id: number;
  kind: StatusKind;
  text: string;
}

/** Small confirmations ("Copied") and errors, announced to screen readers. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastMsg[]>([]);
  const push = useCallback((text: string, kind: StatusKind = "done") => {
    const id = Date.now() + Math.random();
    setItems((xs) => [...xs, { id, kind, text }]);
    window.setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 2600);
  }, []);
  return (
    <ToastContext.Provider value={push}>
      {children}
      <div aria-live="polite" className="no-print fixed bottom-4 right-4 z-30 flex flex-col gap-2">
        {items.map((t) => (
          <div key={t.id} className="rounded-control border border-gray-200 bg-white px-4 py-2 shadow-card">
            <Status kind={t.kind} label={t.text} />
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
