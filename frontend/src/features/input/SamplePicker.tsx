import { useEffect, useState } from "react";
import { ArrowRight, Download, FlaskConical } from "lucide-react";
import { getSamples } from "../../lib/api";
import type { Sample } from "../../lib/types";
import { Button, Card, Chip, OfferDot } from "../../components/ui";

/** SIMULATED sample comparisons: one click runs all seven agents. */
export function SamplePicker({ onSample }: { onSample: (s: Sample) => void }) {
  const [samples, setSamples] = useState<Sample[]>([]);
  useEffect(() => {
    getSamples()
      .then(setSamples)
      .catch(() => setSamples([]));
  }, []);
  if (!samples.length) return null;
  return (
    <Card
      title="Try a sample comparison"
      description="Fictional offer letters with realistic numbers. One click runs all seven agents."
      action={
        <Chip tone="outline" icon={<FlaskConical className="h-3 w-3" />}>
          Simulated samples
        </Chip>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {samples.map((s) => (
          <div key={s.id} className="flex flex-col rounded-card border border-gray-200 p-4 hover:border-arroyo">
            <div className="flex items-center gap-1">
              {s.offers.map((o) => (
                <OfferDot key={o.offer_id} id={o.offer_id} />
              ))}
            </div>
            <h3 className="mt-2 font-semibold text-navy">{s.title}</h3>
            <p className="mt-1 flex-1 text-sm text-gray-600">{s.description}</p>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <Button size="sm" onClick={() => onSample(s)} icon={<ArrowRight className="h-4 w-4" />} iconAfter>
                Compare
              </Button>
              {s.offers.map((o) => (
                <a
                  key={o.file}
                  className="inline-flex items-center gap-1 text-xs text-arroyo hover:underline"
                  href={`/api/samples/file/${o.file}`}
                  download
                >
                  <Download className="h-3 w-3" aria-hidden />
                  {o.offer_id} ({o.format})
                </a>
              ))}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}
