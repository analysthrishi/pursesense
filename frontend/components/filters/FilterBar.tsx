"use client";

import { Filters, LENSES, TEAMS, TONES } from "@/lib/filters";

function Segmented<T extends string>({
  label, value, options, onChange,
}: { label: string; value: T; options: { id: T; label: string }[]; onChange: (id: T) => void }) {
  return (
    <fieldset className="flex items-center gap-2">
      <legend className="sr-only">{label}</legend>
      <span className="text-xs text-muted" aria-hidden>{label}</span>
      <div className="flex rounded-sharp border border-line">
        {options.map((option) => (
          <button key={option.id} type="button" onClick={() => onChange(option.id)}
            aria-pressed={value === option.id}
            className={`px-3 py-1.5 text-xs capitalize ${
              value === option.id ? "bg-gold font-semibold text-bg" : "text-muted hover:text-ink"}`}>
            {option.label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

export default function FilterBar({
  filters, onChange,
}: { filters: Filters; onChange: (next: Partial<Filters>) => void }) {
  return (
    <div className="flex flex-wrap items-center gap-6 rounded-sharp border border-line bg-panel p-3">
      <label className="flex items-center gap-2 text-xs text-muted">
        Team
        <select value={filters.team} onChange={(event) => onChange({ team: event.target.value })}
          className="rounded-sharp border border-line bg-bg px-2 py-1.5 text-xs text-ink">
          <option value="ALL">All teams</option>
          {TEAMS.map((team) => <option key={team}>{team}</option>)}
        </select>
      </label>
      <Segmented label="Tone" value={filters.tone} onChange={(tone) => onChange({ tone })}
        options={TONES.map((t) => ({ id: t, label: t }))} />
      <Segmented label="Lens" value={filters.lens} onChange={(lens) => onChange({ lens })}
        options={[...LENSES]} />
    </div>
  );
}
