import { useRef, useState } from "react";
import { ClipboardPaste, Keyboard, Trash2, Upload } from "lucide-react";
import type { ManualForm, OfferDraft } from "../../lib/types";
import { Button, OfferDot, Segmented, offerBorder } from "../../components/ui";
import { OfferDetailsForm } from "./OfferDetailsForm";
import { ACCEPT } from "./drafts";

/** One offer: upload a file, paste text, or type the terms in. */
export function OfferInputCard({
  draft,
  onChange,
  onRemove,
}: {
  draft: OfferDraft;
  onChange: (p: Partial<OfferDraft>) => void;
  onRemove?: () => void;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [showFix, setShowFix] = useState(false);
  const [showReviews, setShowReviews] = useState(false);
  const set = (k: keyof ManualForm, v: string, numeric = true) =>
    onChange({ form: { ...draft.form, [k]: v === "" ? undefined : numeric ? Number(v) : v } });

  return (
    <section
      className={`rounded-card border border-l-4 border-gray-200 bg-white shadow-card ${offerBorder(draft.offer_id)}`}
    >
      <header className="flex flex-wrap items-center gap-2 border-b border-gray-200 px-4 py-2">
        <OfferDot id={draft.offer_id} />
        <input
          className="min-w-0 flex-1 bg-transparent text-base font-bold text-navy focus:outline-none"
          value={draft.label}
          maxLength={40}
          onChange={(e) => onChange({ label: e.target.value })}
          aria-label={`Name for offer ${draft.offer_id}`}
        />
        <Segmented
          label={`How to add offer ${draft.offer_id}`}
          size="sm"
          value={draft.source}
          onChange={(k) => onChange({ source: k })}
          options={[
            { key: "file", label: "Upload", icon: <Upload className="h-4 w-4" aria-hidden /> },
            { key: "text", label: "Paste", icon: <ClipboardPaste className="h-4 w-4" aria-hidden /> },
            { key: "form", label: "Type in", icon: <Keyboard className="h-4 w-4" aria-hidden /> },
          ]}
        />
        {onRemove && (
          <Button
            variant="ghost"
            size="sm"
            aria-label={`Remove offer ${draft.offer_id}`}
            onClick={onRemove}
            icon={<Trash2 className="h-4 w-4" />}
          />
        )}
      </header>
      <div className="space-y-4 p-4">
        {draft.source === "file" && (
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              const f = e.dataTransfer.files?.[0];
              if (f) onChange({ file: f });
            }}
            onClick={() => fileRef.current?.click()}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && fileRef.current?.click()}
            role="button"
            tabIndex={0}
            aria-label={`Choose the offer letter file for offer ${draft.offer_id}`}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-card border-2 border-dashed px-4 py-8 text-center ${drag ? "border-arroyo bg-arroyo-tint" : "border-gray-300 hover:border-arroyo"}`}
          >
            <Upload className="h-6 w-6 text-arroyo" aria-hidden />
            {draft.file ? (
              <p className="mt-2 text-sm font-semibold text-navy">
                {draft.file.name}{" "}
                <span className="font-normal text-gray-600">({Math.ceil(draft.file.size / 1024)} KB)</span>
              </p>
            ) : (
              <p className="mt-2 text-sm text-gray-600">
                <span className="font-semibold text-navy">Drop your offer letter</span> or click to choose
              </p>
            )}
            <p className="mt-1 text-xs text-gray-600">
              PDF, PNG or JPG (read with offline OCR), DOCX or TXT · up to 10 MB
            </p>
            <input
              ref={fileRef}
              type="file"
              accept={ACCEPT}
              className="hidden"
              onChange={(e) => onChange({ file: e.target.files?.[0] ?? null })}
            />
          </div>
        )}
        {draft.source === "text" && (
          <textarea
            className="input h-40 font-mono text-xs"
            placeholder="Paste the offer email or letter here…"
            value={draft.text}
            onChange={(e) => onChange({ text: e.target.value })}
            maxLength={60000}
            aria-label={`Offer ${draft.offer_id} text`}
          />
        )}
        {draft.source === "form" && <OfferDetailsForm form={draft.form} set={set} />}
        {draft.source !== "form" && (
          <div>
            <Button variant="ghost" size="sm" onClick={() => setShowFix(!showFix)} aria-expanded={showFix}>
              {showFix ? "Hide corrections" : "Add or correct details"}
            </Button>
            {showFix && (
              <div className="mt-2 rounded-card bg-gray-50 p-4">
                <p className="mb-2 text-xs text-gray-600">
                  Anything you type here replaces what we read from the letter. Leave blank to use the letter.
                </p>
                <OfferDetailsForm form={draft.form} set={set} corrections />
              </div>
            )}
          </div>
        )}
        <div>
          <Button variant="ghost" size="sm" onClick={() => setShowReviews(!showReviews)} aria-expanded={showReviews}>
            {showReviews ? "Hide reviews" : "Paste employee reviews (optional)"}
          </Button>
          {showReviews && (
            <textarea
              className="input mt-2 h-24 text-xs"
              placeholder="Paste a few reviews. They stay in memory only."
              value={draft.reviews}
              onChange={(e) => onChange({ reviews: e.target.value })}
              maxLength={20000}
              aria-label={`Employee reviews for offer ${draft.offer_id}`}
            />
          )}
        </div>
      </div>
    </section>
  );
}
