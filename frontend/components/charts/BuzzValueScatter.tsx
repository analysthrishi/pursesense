"use client";

import {
  CartesianGrid, LabelList, ReferenceArea, ReferenceLine, ResponsiveContainer, Scatter,
  ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";
import Panel from "@/components/ui/Panel";
import { price } from "@/lib/format";
import type { Player } from "@/lib/types";

const AXIS = { stroke: "#27272a", tick: { fill: "#a1a1aa", fontSize: 12 } };
// Axis sizes are fixed so the quadrant captions can sit just inside the plot
// area, clear of the tick numbers: left = Y axis 52 + 8, bottom = margin 16 +
// X axis 40 + 8, right = margin 24 + 8. The top captions stay in the top margin,
// above the plot, so labels of players near 100% never print over them.
const Y_AXIS_WIDTH = 52;
const X_AXIS_HEIGHT = 40;
const MARGIN = { top: 24, right: 24, bottom: 16, left: 0 };
const QUADRANTS = [
  ["left-[60px] top-1", "Hidden Gem / Bargain"],
  ["right-8 top-1", "Consensus Star / Worth It"],
  ["left-[60px] bottom-16", "Low Priority"],
  ["right-8 bottom-16", "Overhyped"],
];

// Unsold players have no price to judge, so they sit in a strip under 0% instead of
// on the Value axis. The domain leaves room below the strip for the bottom captions.
const Y_DOMAIN: [number, number] = [-30, 114];
const UNSOLD_Y = -10;
const UNSOLD_STRIP: [number, number] = [-18, -2];

// colour and shape both tell the results apart, so it reads without colour vision
const SERIES = [
  { key: "sold", text: "Sold", color: "#4ade80", shape: "circle" },
  { key: "unsold", text: "Unsold", color: "#f87171", shape: "diamond" },
  { key: "pending", text: "No result yet", color: "#d4af37", shape: "square" },
] as const;
type SeriesKey = (typeof SERIES)[number]["key"];

const seriesOf = (p: Player): SeriesKey =>
  p.status === "Sold" ? "sold" : p.quadrant === "unsold" ? "unsold" : "pending";

type Point = Player & { plot_y: number | null; label: string };

const count = (n: number, noun: string) => `${n} ${noun}${n === 1 ? "" : "s"}`;

/**
 * The four tooltip lines, the same shape for every plotted point:
 *   name
 *   <result> · Base price <price>
 *   Buzz: <0-100> / 100 (relative to the most-discussed player) · <n> comments
 *   Fan sentiment: <positive> of <n> opinionated comments are positive (<pct>%)
 */
function describe(p: Player) {
  const kind = seriesOf(p);
  const result = kind === "sold" ? `Sold to ${p.team_code} for ${price(p.sold_price)}`
    : kind === "unsold" ? "Unsold so far" : "Not sold yet";
  const base = p.base_price == null ? "Base price not listed" : `Base price ${price(p.base_price)}`;
  const n = p.value_comments;
  const pct = p.value_approval_pct;
  // pct is rounded to 0.1, so for fewer than 1,000 comments this recovers the exact count
  const positive = pct == null ? 0 : Math.round((pct / 100) * n);
  const sentiment = kind === "unsold" ? "not scored for unsold players (no price to judge)"
    : pct == null ? `no positive or negative comments${kind === "sold" ? " since the sale" : ""} yet`
    : `${positive} of ${n} opinionated ${n === 1 ? "comment" : "comments"}`
      + `${kind === "sold" ? " since the sale" : ""} ${n === 1 ? "is" : "are"} positive (${Math.round(pct)}%)`;
  return {
    title: p.name,
    status: `${result} · ${base}`,
    buzz: `Buzz: ${Math.round(p.buzz_score)} / 100 (relative to the most-discussed player) · ${count(p.mention_count, "comment")}`,
    sentiment: `Fan sentiment: ${sentiment}`,
  };
}

function Details({ active, payload }: { active?: boolean; payload?: readonly { payload: Point }[] }) {
  const p = payload?.[0]?.payload;
  if (!active || !p) return null;
  const line = describe(p);
  return (
    <div className="max-w-lg rounded-sharp border border-line bg-bg p-3 text-xs">
      <p className="text-sm font-semibold">{line.title}</p>
      <p className="text-muted">{line.status}</p>
      <p>{line.buzz}</p>
      <p>{line.sentiment}</p>
    </div>
  );
}

function resultOf(p: Player) {
  if (p.status === "Sold") return `Sold ${p.team_code} ${price(p.sold_price)}`;
  return p.status === "Unsold" ? "Unsold" : "-";
}

export default function BuzzValueScatter({ players }: { players: Player[] }) {
  const plotted = players.filter((p) => p.quadrant !== "low_signal");
  const quiet = players.length - plotted.length;
  const yOf = (p: Player) => (p.quadrant === "unsold" ? UNSOLD_Y : p.value_approval_pct);
  // name the busiest players, skipping any that would print over another name
  const placed: Player[] = [];
  for (const p of plotted) {
    const crowded = placed.some((q) => Math.abs(q.buzz_score - p.buzz_score) < 9
      && Math.abs((yOf(q) ?? 0) - (yOf(p) ?? 0)) < 10);
    if (!crowded && placed.length < 5) placed.push(p);
  }
  const named = new Set(placed.map((p) => p.player_id));
  const data: Point[] = plotted.map((p) => ({
    ...p, plot_y: yOf(p), label: named.has(p.player_id) ? p.name : "",
  }));

  return (
    <Panel title="Buzz vs. Value" note="Auction players with a positive or negative comment; unsold players need 10+ mentions">
      <div className="mb-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted">
        {SERIES.map((s) => (
          <span key={s.key} className="flex items-center gap-1.5">
            <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true">
              {s.shape === "circle" && <circle cx="5" cy="5" r="4.5" fill={s.color} />}
              {s.shape === "square" && <rect x=".5" y=".5" width="9" height="9" fill={s.color} />}
              {s.shape === "diamond" && <polygon points="5,0 10,5 5,10 0,5" fill={s.color} />}
            </svg>
            {s.text}
          </span>
        ))}
        <span>Unsold players sit in the strip under 0%: nobody paid, so there is no price to judge</span>
      </div>
      <div className="relative h-[420px]">
        {QUADRANTS.map(([position, text]) => (
          <span key={text} className={`absolute ${position} text-xs uppercase tracking-wider text-muted`}>
            {text}
          </span>
        ))}
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={MARGIN}>
            <CartesianGrid stroke="#1c1c1f" />
            <XAxis type="number" dataKey="buzz_score" domain={[0, 100]} name="Buzz"
              height={X_AXIS_HEIGHT} {...AXIS}
              label={{ value: "Buzz index", position: "insideBottom", offset: 0, fill: "#a1a1aa", fontSize: 12 }} />
            {/* room under 0% and over 100% keeps the captions off the points */}
            <YAxis type="number" dataKey="plot_y" domain={Y_DOMAIN}
              ticks={[0, 25, 50, 75, 100]} name="Value" unit="%" width={Y_AXIS_WIDTH} {...AXIS} />
            <ReferenceArea y1={UNSOLD_STRIP[0]} y2={UNSOLD_STRIP[1]} fill="#f87171" fillOpacity={0.08}
              stroke="#f87171" strokeOpacity={0.25} ifOverflow="visible" />
            <ReferenceLine x={50} stroke="#d4af37" strokeOpacity={0.5} />
            <ReferenceLine y={50} stroke="#d4af37" strokeOpacity={0.5} />
            <Tooltip content={<Details />} cursor={false} />
            {SERIES.map((s) => (
              <Scatter key={s.key} data={data.filter((p) => seriesOf(p) === s.key)} fill={s.color}
                shape={s.shape} stroke="#111113" strokeWidth={2} isAnimationActive={false}>
                <LabelList dataKey="label" position="top" fill="#f5f5f4" fontSize={11} />
              </Scatter>
            ))}
          </ScatterChart>
        </ResponsiveContainer>
        {!data.length && (
          <p className="absolute inset-0 flex items-center justify-center text-sm text-muted">
            No auction player has enough signal yet.
          </p>
        )}
      </div>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-muted">
          Table view: {players.length} mentioned auction players, {quiet} without enough signal
        </summary>
        <div className="mt-2 max-h-72 overflow-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead className="text-muted">
              <tr><th className="py-1">Player</th><th>Result</th><th>Mentions</th><th>Buzz</th><th>Value</th><th>Pos + neg comments</th></tr>
            </thead>
            <tbody>
              {players.slice(0, 100).map((p) => (
                <tr key={p.player_id} className="border-t border-line">
                  <td className="py-1">{p.name}</td>
                  <td>{resultOf(p)}</td>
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
