import type { Profile } from "../../lib/types";
import { Card, NumberField, Segmented, SelectField, Slider, TextField } from "../../components/ui";

const PRIORITIES: [keyof Profile["priorities"], string][] = [
  ["outdoors", "Outdoors and nature"],
  ["nightlife", "Nightlife and young professionals"],
  ["weather", "Nice weather"],
  ["commute", "Short commute"],
  ["family", "Close to family"],
];

/** The user's own assumptions: costs that follow them anywhere, housing, and lifestyle priorities. */
export function ProfilePanel({ profile, setProfile }: { profile: Profile; setProfile: (p: Profile) => void }) {
  const set = (patch: Partial<Profile>) => setProfile({ ...profile, ...patch });
  const num = (v: string) => Math.max(0, Number(v) || 0);
  return (
    <div className="min-w-0 space-y-6">
      <Card title="About you" description="Used by every agent that needs it, and only those.">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <NumberField
              label="Student loans ($/mo)"
              value={profile.student_loan_monthly}
              onChange={(v) => set({ student_loan_monthly: num(v) })}
            />
            <NumberField
              label="Other fixed costs ($/mo)"
              value={profile.extras_monthly}
              onChange={(v) => set({ extras_monthly: num(v) })}
            />
          </div>
          <div>
            <span className="field-label">Housing</span>
            <Segmented
              label="Housing"
              value={profile.housing}
              onChange={(h) => set({ housing: h })}
              options={[
                { key: "alone", label: "Live alone" },
                { key: "roommates", label: "With roommates" },
              ]}
            />
            {profile.housing === "roommates" && (
              <div className="mt-2">
                <SelectField
                  label="Roommates"
                  value={String(profile.roommates)}
                  onChange={(v) => set({ roommates: Number(v) })}
                >
                  {[1, 2, 3].map((n) => (
                    <option key={n} value={n}>
                      {n} roommate{n > 1 ? "s" : ""}
                    </option>
                  ))}
                </SelectField>
              </div>
            )}
          </div>
          <Slider
            label="Your 401(k) contribution"
            value={profile.contribution_401k_pct}
            min={0}
            max={20}
            format={(v) => `${v}%`}
            onChange={(v) => set({ contribution_401k_pct: v })}
          />
          <TextField
            label="Home city (for distance to family)"
            placeholder="e.g. Tucson, AZ"
            value={profile.home_city}
            maxLength={80}
            onChange={(v) => set({ home_city: v || null })}
          />
          <TextField
            label="Where you'd live if an offer is remote"
            placeholder="e.g. Denver, CO"
            value={profile.remote_city}
            maxLength={80}
            onChange={(v) => set({ remote_city: v || null })}
          />
          <NumberField
            label="Health premium ($/mo, optional)"
            placeholder="Blank = national average ($120)"
            value={profile.health_premium_monthly}
            onChange={(v) => set({ health_premium_monthly: v === "" ? null : num(v) })}
          />
        </div>
      </Card>
      <Card title="What matters to you" description="0 = don't care, 5 = very important.">
        <div className="space-y-4">
          {PRIORITIES.map(([k, l]) => (
            <Slider
              key={k}
              label={l}
              value={profile.priorities[k]}
              min={0}
              max={5}
              onChange={(v) => set({ priorities: { ...profile.priorities, [k]: v } })}
            />
          ))}
        </div>
      </Card>
    </div>
  );
}
