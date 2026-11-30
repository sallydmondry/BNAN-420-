import { Component, type ErrorInfo, type ReactNode } from "react";

interface State {
  error: Error | null;
}

/** Shows a clear message instead of a blank page if anything in the UI throws. */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("TrueOffer UI error", error, info.componentStack);
  }

  render(): ReactNode {
    if (!this.state.error) return this.props.children;
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <h1 className="text-2xl font-extrabold text-navy">Something went wrong showing this page</h1>
        <p className="mt-4 text-gray-700">
          The most common cause is an older copy of TrueOffer still running in the background. Close all TrueOffer
          Terminal windows, then double-click <b>Start TrueOffer.command</b> again; it will offer to stop the old copy.
        </p>
        <button
          type="button"
          className="mt-6 rounded-control bg-navy px-6 py-2 font-semibold text-white"
          onClick={() => window.location.assign("/")}
        >
          Back to the start
        </button>
      </div>
    );
  }
}
