import { ExternalLink, FlaskConical } from "lucide-react";
import type { SourceRef } from "../../../lib/types";
import { Chip } from "../../../components/ui";

/** "Source: …" line under a number, linking to the dataset. */
export function Source({ s }: { s: SourceRef | null | undefined }) {
  if (!s) return null;
  const body = (
    <>
      {s.name}
      {s.data_year ? ` (${s.data_year})` : ""}
    </>
  );
  return (
    <span className="text-xs text-gray-600">
      {!s.real && (
        <Chip tone="outline" icon={<FlaskConical className="h-3 w-3" aria-hidden />}>
          Simulated
        </Chip>
      )}{" "}
      Source:{" "}
      {s.url ? (
        <a className="text-arroyo hover:underline" href={s.url} target="_blank" rel="noreferrer noopener">
          {body} <ExternalLink className="inline h-3 w-3" aria-hidden />
        </a>
      ) : (
        body
      )}
    </span>
  );
}
