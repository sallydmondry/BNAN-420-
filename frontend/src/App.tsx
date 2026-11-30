import { useCallback, useEffect, useRef, useState } from "react";
import { followRun, getSamples, startCompare } from "./lib/api";
import {
  DEFAULT_PROFILE,
  type OfferDraft,
  type PipelineResult,
  type Profile,
  type ProgressEvent,
  type Sample,
} from "./lib/types";
import { ToastProvider } from "./components/ui";
import InputView from "./features/input/InputView";
import { newDraft } from "./features/input/drafts";
import PipelineView from "./features/pipeline/PipelineView";
import ResultsView from "./features/results/ResultsView";

type View = "input" | "running" | "results";

export default function App() {
  const [view, setView] = useState<View>("input");
  const [profile, setProfile] = useState<Profile>(DEFAULT_PROFILE);
  const [offers, setOffers] = useState<OfferDraft[]>([newDraft("A"), newDraft("B")]);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [result, setResult] = useState<PipelineResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const stop = useRef<(() => void) | null>(null);

  const run = useCallback(async (p: Profile, drafts: OfferDraft[], sampleId?: string) => {
    setError(null);
    setEvents([]);
    setResult(null);
    setView("running");
    try {
      const id = await startCompare(p, drafts, sampleId);
      stop.current = followRun(
        id,
        (e) => setEvents((prev) => [...prev, e]),
        (r) => setResult(r),
        (m) => {
          setError(m);
          setView("input");
        },
      );
    } catch (e) {
      setError((e as Error).message);
      setView("input");
    }
  }, []);

  const runSample = useCallback(
    (s: Sample) => {
      const p: Profile = {
        ...DEFAULT_PROFILE,
        ...s.profile,
        priorities: { ...DEFAULT_PROFILE.priorities, ...(s.profile.priorities ?? {}) },
        weights: { ...DEFAULT_PROFILE.weights, ...(s.profile.weights ?? {}) },
      };
      setProfile(p);
      void run(p, [], s.id);
    },
    [run],
  );

  useEffect(() => () => stop.current?.(), []);
  // Deep link for demos: /?sample=<sample-id> runs that SIMULATED sample immediately.
  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("sample");
    if (!id) return;
    getSamples()
      .then((all) => {
        const s = all.find((x) => x.id === id);
        if (s) runSample(s);
      })
      .catch(() => undefined);
  }, [runSample]);
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [view]);
  const showResults = useCallback(() => setView("results"), []);

  return (
    <ToastProvider>
      <div className="min-h-screen overflow-x-clip">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-40 focus:rounded-control focus:bg-white focus:px-4 focus:py-2"
        >
          Skip to content
        </a>
        <header className="no-print border-b border-gray-200 bg-white">
          <div className="mx-auto flex max-w-content items-center justify-between px-4 py-2 sm:px-6">
            <button
              className="flex items-center gap-2"
              onClick={() => {
                stop.current?.();
                setView("input");
              }}
              aria-label="TrueOffer home"
            >
              <img src="/favicon.svg" alt="" className="h-8 w-8" />
              <span className="text-lg font-extrabold tracking-tight text-navy">
                True<span className="text-red">Offer</span>
              </span>
            </button>
            <span className="hidden text-sm text-gray-600 sm:block">What your job offer is really worth</span>
          </div>
        </header>
        <main id="main" className="mx-auto max-w-content px-4 py-6 sm:px-6 sm:py-10">
          {view === "input" && (
            <InputView
              profile={profile}
              setProfile={setProfile}
              offers={offers}
              setOffers={setOffers}
              onCompare={() => void run(profile, offers)}
              onSample={runSample}
              error={error}
            />
          )}
          {view === "running" && <PipelineView events={events} finished={result !== null} onContinue={showResults} />}
          {view === "results" && result && <ResultsView result={result} onRestart={() => setView("input")} />}
        </main>
        <footer className="border-t border-gray-200 bg-white">
          <div className="mx-auto max-w-content px-4 py-6 text-xs text-gray-600 sm:px-6">
            TrueOffer · BNAN 420 final project. Estimates for comparison only, not tax, legal or financial advice.
            Sample companies and reviews are simulated.
          </div>
        </footer>
      </div>
    </ToastProvider>
  );
}
