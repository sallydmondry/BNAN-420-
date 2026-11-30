import { createContext, useContext } from "react";
import type { StatusKind } from "./Status";

/** Show a short toast: ``toast("Copied")`` or ``toast("Couldn't copy", "warn")``. */
export const ToastContext = createContext<(text: string, kind?: StatusKind) => void>(() => undefined);

/** The toast function from the nearest ToastProvider. */
export const useToast = () => useContext(ToastContext);
