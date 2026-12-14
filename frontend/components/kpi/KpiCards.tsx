import type { Dashboard } from "@/lib/types";

const CARDS = [
  { key: "buzzing", label: "Buzzing", hint: "Buzz 50 or more" },
  { key: "worth_it", label: "Worth It", hint: "High buzz, value 50% or more" },
  { key: "bargains", label: "Bargains", hint: "Low buzz, value 50% or more" },
  { key: "overhyped", label: "Overhyped", hint: "High buzz, value under 50%" },
] as const;

export default function KpiCards({ kpis }: { kpis: Dashboard["kpis"] }) {
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {CARDS.map((card) => {
        const value = kpis?.[card.key];
        return (
          <div key={card.key} className="rounded-sharp border border-line bg-panel p-4">
            <p className="text-xs uppercase tracking-wider text-gold">{card.label}</p>
            <p className="mt-1 text-4xl font-semibold">{value ? value.count : "-"}</p>
            <p className="mt-1 truncate text-sm" title={value?.top.join(", ")}>
              {value?.top.length ? value.top.join(", ") : "None yet"}
            </p>
            <p className="mt-1 text-xs text-muted">{card.hint}</p>
          </div>
        );
      })}
    </div>
  );
}
