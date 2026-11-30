import type { ManualForm } from "../../lib/types";
import { NumberField, SelectField, TextField } from "../../components/ui";

type Setter = (k: keyof ManualForm, v: string, numeric?: boolean) => void;

/** Offer terms typed by hand. ``corrections`` shows only the fields people most often need to fix. */
export function OfferDetailsForm({
  form,
  set,
  corrections = false,
}: {
  form: ManualForm;
  set: Setter;
  corrections?: boolean;
}) {
  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
      <TextField label="Company" value={form.company} onChange={(v) => set("company", v, false)} wide />
      <TextField label="Job title" value={form.job_title} onChange={(v) => set("job_title", v, false)} wide />
      <TextField label="Office city" value={form.office_city} onChange={(v) => set("office_city", v, false)} />
      <TextField
        label="State (2 letters)"
        value={form.office_state}
        maxLength={2}
        onChange={(v) => set("office_state", v.toUpperCase().slice(0, 2), false)}
      />
      <NumberField label="Base salary ($/yr)" value={form.base_salary} onChange={(v) => set("base_salary", v)} />
      <NumberField label="Signing bonus ($)" value={form.signing_bonus} onChange={(v) => set("signing_bonus", v)} />
      {!corrections && (
        <>
          <NumberField
            label="Hourly rate ($/hr)"
            value={form.hourly_rate}
            onChange={(v) => set("hourly_rate", v)}
            hint="If paid hourly"
          />
          <NumberField label="Hours per week" value={form.hours_per_week} onChange={(v) => set("hours_per_week", v)} />
          <NumberField
            label="Bonus target (% of base)"
            value={form.bonus_target_pct}
            onChange={(v) => set("bonus_target_pct", v)}
          />
          <NumberField label="Paid time off (days)" value={form.pto_days} onChange={(v) => set("pto_days", v)} />
          <NumberField
            label="401(k) match rate (%)"
            value={form.match_rate_pct}
            onChange={(v) => set("match_rate_pct", v)}
            hint="100 = dollar for dollar"
          />
          <NumberField
            label="…on the first (% of pay)"
            value={form.match_up_to_pct}
            onChange={(v) => set("match_up_to_pct", v)}
          />
          <NumberField label="Relocation ($)" value={form.relocation} onChange={(v) => set("relocation", v)} />
          <NumberField
            label="Employer HSA ($/yr)"
            value={form.hsa_employer_annual}
            onChange={(v) => set("hsa_employer_annual", v)}
          />
          <NumberField
            label="Equity value ($)"
            value={form.equity_value_usd}
            onChange={(v) => set("equity_value_usd", v)}
          />
          <NumberField
            label="Vesting (years)"
            value={form.equity_vesting_years}
            onChange={(v) => set("equity_vesting_years", v)}
          />
          <SelectField
            label="Work arrangement"
            value={form.work_arrangement ?? ""}
            onChange={(v) => set("work_arrangement", v, false)}
            wide
          >
            <option value="">Not stated</option>
            <option value="onsite">On-site</option>
            <option value="hybrid">Hybrid</option>
            <option value="remote">Remote</option>
          </SelectField>
        </>
      )}
    </div>
  );
}
