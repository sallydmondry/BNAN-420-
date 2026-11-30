import { ArrowRight, FileText, Lock, Plus } from "lucide-react";
import type { OfferDraft, OfferId, Profile, Sample } from "../../lib/types";
import { Button } from "../../components/ui";
import { OfferInputCard } from "./OfferInputCard";
import { ProfilePanel } from "./ProfilePanel";
import { SamplePicker } from "./SamplePicker";
import { isReady, newDraft } from "./drafts";

interface Props {
  profile: Profile;
  setProfile: (p: Profile) => void;
  offers: OfferDraft[];
  setOffers: (o: OfferDraft[]) => void;
  onCompare: () => void;
  onSample: (s: Sample) => void;
  error: string | null;
}

/** Start screen: hero, samples, the user's offers and profile, and one primary action. */
export default function InputView({ profile, setProfile, offers, setOffers, onCompare, onSample, error }: Props) {
  const update = (i: number, patch: Partial<OfferDraft>) =>
    setOffers(offers.map((o, j) => (j === i ? { ...o, ...patch } : o)));
  const ready = offers.length >= 2 && offers.every(isReady);
  const nextId = (["A", "B", "C"] as OfferId[]).find((x) => !offers.some((o) => o.offer_id === x));

  return (
    <div className="space-y-8">
      <section className="rounded-card bg-navy px-6 py-12 text-white sm:px-12">
        <p className="text-sm font-semibold uppercase tracking-wide text-rain">For college seniors and new grads</p>
        <h1 className="mt-2 max-w-3xl text-3xl font-extrabold leading-tight sm:text-4xl">
          The bigger salary isn't always the better offer.
        </h1>
        <p className="mt-4 max-w-2xl text-base text-white sm:text-lg">
          Add 2–3 job offers in different cities. Seven agents work out how much money each one leaves you every month
          after taxes, rent and living costs, and how it fits the life you want. Every number is traced to public data.
        </p>
        <div className="mt-6 flex flex-wrap gap-4 text-sm text-white">
          <span className="inline-flex items-center gap-1">
            <Lock className="h-4 w-4 text-rain" aria-hidden /> Processed in memory, never stored
          </span>
          <span className="inline-flex items-center gap-1">
            <FileText className="h-4 w-4 text-rain" aria-hidden /> PDF, image, Word or pasted text
          </span>
        </div>
      </section>

      <SamplePicker onSample={onSample} />

      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <div className="min-w-0 space-y-4">
          <h2 className="text-lg font-bold text-navy">Your offers</h2>
          {offers.map((o, i) => (
            <OfferInputCard
              key={o.offer_id}
              draft={o}
              onChange={(p) => update(i, p)}
              onRemove={offers.length > 2 ? () => setOffers(offers.filter((_, j) => j !== i)) : undefined}
            />
          ))}
          {nextId && offers.length < 3 && (
            <Button
              className="w-full border-dashed"
              onClick={() => setOffers([...offers, newDraft(nextId)])}
              icon={<Plus className="h-4 w-4" />}
            >
              Add a third offer
            </Button>
          )}
        </div>
        <ProfilePanel profile={profile} setProfile={setProfile} />
      </div>

      <div className="sticky bottom-4 z-10 flex flex-col items-center gap-2">
        {error && (
          <p role="alert" className="rounded-control bg-red-tint px-4 py-2 text-sm font-medium text-red">
            {error}
          </p>
        )}
        <Button
          variant="primary"
          size="lg"
          className="shadow-card"
          disabled={!ready}
          onClick={onCompare}
          icon={<ArrowRight className="h-5 w-5" />}
          iconAfter
        >
          Compare my offers
        </Button>
        {!ready && (
          <p className="rounded-control bg-white/90 px-2 text-xs text-gray-600">
            Add at least two offers: a file, pasted text, or salary and city in the form.
          </p>
        )}
      </div>
    </div>
  );
}
