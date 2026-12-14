"use client";

import {
  CartesianGrid, LabelList, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart,
  Tooltip, XAxis, YAxis,
} from "recharts";
import Panel from "@/components/ui/Panel";
import { price } from "@/lib/format";
import type { Player } from "@/lib/types";

const AXIS = { stroke: "#27272a", tick: { fill: "#a1a1aa", fontSize: 12 } };
const QUADRANTS = [
  ["left-12 top-2", "Hidden Gem / Bargain"],
  ["right-4 top-2", "Consensus Star / Worth It"],
  ["left-12 bottom-12", "Low Priority"],
  ["right-4 bottom-12", "Overhyped"],
];

function Details({ active, payload }: { active?: boolean; payload?: readonly { payload: Player }[] }) {
  const p = payload?.[0]?.payload;
  if (!active || !p) return null;
  return (
    <div className="rounded-sharp border border-line bg-bg p-3 text-xs">
      <p className="text-sm font-semibold">{p.name}</p>
      <p className="text-muted">{p.team_code || p.status} | Base price {price(p.base_price)}</p>
      <p>Buzz {p.buzz_score} from {p.mention_count} mentions</p>
      <p>Value {p.value_approval_pct}% of {p.value_comments} price judgements</p>
    </div>
  );
}

export default function BuzzValueScatter({ players }: { players: Player[] }) {
  const plotted = players.filter((p) => p.quadrant !== "low_signal");
  const quiet = players.length - plotted.length;
  // name the busiest players, skipping any that would print over another name
  const placed: Player[] = [];
  for (const p of plotted) {
    const crowded = placed.some((q) => Math.abs(q.buzz_score - p.buzz_score) < 9
      && Math.abs((q.value_approval_pct ?? 0) - (p.value_approval_pct ?? 0)) < 10);
    if (!crowded && placed.length < 8) placed.push(p);
  }
  const named = new Set(placed.map((p) => p.player_id));
  const data = plotted.map((p) => ({ ...p, label: named.has(p.player_id) ? p.name : "" }));

  return (
    <Panel title="Buzz vs. Value" note="Players with at least 5 price judgements">
      <div className="relative h-[420px]">
        {QUADRANTS.map(([position, text]) => (
          <span key={text} className={`absolute ${position} text-xs uppercase tracking-wider text-muted`}>
            {text}
          </span>
        ))}
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 24, right: 24, bottom: 16, left: 0 }}>
            <CartesianGrid stroke="#1c1c1f" />
            <XAxis type="number" dataKey="buzz_score" domain={[0, 100]} name="Buzz" {...AXIS}
              label={{ value: "Buzz index", position: "insideBottom", offset: -8, fill: "#a1a1aa", fontSize: 12 }} />
            <YAxis type="number" dataKey="value_approval_pct" domain={[-4, 116]} ticks={[0, 25, 50, 75, 100]} name="Value" unit="%" {...AXIS} />
            <ReferenceLine x={50} stroke="#d4af37" strokeOpacity={0.5} />
            <ReferenceLine y={50} stroke="#d4af37" strokeOpacity={0.5} />
            <Tooltip content={<Details />} cursor={false} />
            <Scatter data={data} fill="#d4af37" stroke="#111113" strokeWidth={2} isAnimationActive={false}>
              <LabelList dataKey="label" position="top" fill="#f5f5f4" fontSize={11} />
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
        {!data.length && (
          <p className="absolute inset-0 flex items-center justify-center text-sm text-muted">
            No player has 5 price judgements yet.
          </p>
        )}
      </div>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-muted">
          Table view: {players.length} mentioned players, {quiet} without enough signal
        </summary>
        <div className="mt-2 max-h-72 overflow-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead className="text-muted">
              <tr><th className="py-1">Player</th><th>Mentions</th><th>Buzz</th><th>Value</th><th>Judgements</th></tr>
            </thead>
            <tbody>
              {players.slice(0, 100).map((p) => (
                <tr key={p.player_id} className="border-t border-line">
                  <td className="py-1">{p.name}</td>
                  <td>{p.mention_count}</td>
                  <td>{p.buzz_score}</td>
                  <td>{p.value_approval_pct === null ? "-" : `${p.value_approval_pct}%`}</td>
                  <td>{p.value_comments}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </Panel>
  );
}
