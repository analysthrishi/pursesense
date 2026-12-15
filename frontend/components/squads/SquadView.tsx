"use client";

import { Fragment, useState } from "react";
import Panel from "@/components/ui/Panel";
import { useApi } from "@/lib/api";
import { price } from "@/lib/format";
import type { Squads } from "@/lib/types";

export default function SquadView() {
  const { data, failed } = useApi<Squads>("/squads");
  const [open, setOpen] = useState<string | null>(null);

  if (!data) {
    return <p className="text-muted">{failed ? "Could not load squads. Retrying." : "Loading squads"}</p>;
  }
  const asOf = data.franchises[0]?.as_of;
  const purse = data.franchises.reduce((sum, f) => sum + f.remaining_purse, 0);
  const slots = data.franchises.reduce((sum, f) => sum + f.slots_left, 0);
  const cards = [
    ["Total purse available", `Rs ${purse.toFixed(2)} cr`],
    ["Open slots", String(slots)],
    ["Retained and traded players", String(data.players.length)],
  ];

  return (
    <>
      <p className="rounded-sharp border border-gold p-3 text-sm">
        Starts from the official IPL auction teams page as of {asOf}: retained and traded players
        with their prices, and each team&apos;s remaining purse. Auction sales are added by hand
        as they are confirmed, so this can trail the live auction by a few minutes.
      </p>
      <div className="grid grid-cols-3 gap-4">
        {cards.map(([label, value]) => (
          <div key={label} className="rounded-sharp border border-line bg-panel p-4">
            <p className="text-xs uppercase tracking-wider text-gold">{label}</p>
            <p className="mt-1 text-3xl font-semibold">{value}</p>
          </div>
        ))}
      </div>
      <Panel title="Squad & Purse Tracker" note="Select a team to list its players">
        <table className="w-full text-left text-sm tabular-nums">
          <thead className="text-xs text-muted">
            <tr>
              <th className="py-2">Franchise</th>
              <th className="text-right">Retained</th>
              <th className="text-right">Open slots</th>
              <th className="text-right">Remaining purse</th>
            </tr>
          </thead>
          <tbody>
            {data.franchises.map((f) => (
              <Fragment key={f.team_code}>
                <tr className="border-t border-line">
                  <td className="py-2">
                    <button type="button" aria-expanded={open === f.team_code}
                      onClick={() => setOpen(open === f.team_code ? null : f.team_code)}
                      className="text-left hover:text-gold">
                      <span className="mr-2 text-muted">{open === f.team_code ? "-" : "+"}</span>
                      {f.name}
                    </button>
                  </td>
                  <td className="text-right">{f.retained_count}</td>
                  <td className="text-right">{f.slots_left}</td>
                  <td className="text-right">Rs {f.remaining_purse.toFixed(2)} cr</td>
                </tr>
                {open === f.team_code && (
                  <tr className="border-t border-line bg-bg">
                    <td colSpan={4} className="p-3">
                      <ul className="grid grid-cols-1 gap-x-8 gap-y-1 sm:grid-cols-2 md:grid-cols-3">
                        {data.players
                          .filter((p) => p.team_code === f.team_code)
                          .sort((a, b) => (b.squad_price ?? 0) - (a.squad_price ?? 0)
                            || a.name.localeCompare(b.name))
                          .map((p) => (
                            <li key={p.player_id} className="flex items-baseline justify-between gap-3">
                              <span>
                                {p.name}
                                {p.status === "Traded" && <span className="ml-2 text-xs text-gold">Traded in</span>}
                                {p.status === "Sold" && <span className="ml-2 text-xs text-gold">Bought at auction</span>}
                              </span>
                              <span className="shrink-0 text-muted">{price(p.squad_price)}</span>
                            </li>
                          ))}
                      </ul>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </Panel>
    </>
  );
}
