import { useId, useState, type ReactNode } from "react";
import { GLOSSARY, type GlossaryTerm } from "../../lib/glossary";

/** A term of art with a plain-language tooltip (hover or keyboard focus). */
export function Term({ term, children }: { term: GlossaryTerm; children?: ReactNode }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-block">
      <button
        type="button"
        aria-describedby={id}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
        className="cursor-help border-b border-dotted border-gray-500 text-left"
      >
        {children ?? term}
      </button>
      <span
        role="tooltip"
        id={id}
        className={`absolute bottom-full left-0 z-20 mb-2 w-64 rounded-control bg-tinta px-3 py-2 text-xs font-normal normal-case leading-snug tracking-normal text-white shadow-card ${open ? "block" : "hidden"}`}
      >
        {GLOSSARY[term]}
      </span>
    </span>
  );
}
