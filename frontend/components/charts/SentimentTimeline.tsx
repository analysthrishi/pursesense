"use client";

import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import Panel from "@/components/ui/Panel";
import type { Tone } from "@/lib/filters";
import { clock, day, dayClock } from "@/lib/format";
import type { Point } from "@/lib/types";

const SERIES = [
  { key: "positive", name: "Positive", color: "#199e70", dash: undefined },
  { key: "neutral", name: "Neutral", color: "#8b8b93", dash: "5 4" },
  { key: "negative", name: "Negative", color: "#e5484d", dash: undefined },
] as const;

const MIN_COMMENTS = 5;
// Same width on both Y axes, so the two plots line up under the shared cursor.
const Y_AXIS_WIDTH = 48;
const AXIS = { stroke: "#27272a", tick: { fill: "#a1a1aa", fontSize: 12 } };
const TOOLTIP = { background: "#0b0b0c", border: "1px solid #27272a", borderRadius: 2, fontSize: 12 };

/** Over more than 36 hours, 15-minute points are noise: add them up per day. */
function toSeries(points: Point[]) {
  if (!points.length) return { daily: false, data: [], domain: undefined };
  const span = Date.parse(points[points.length - 1].timestamp) - Date.parse(points[0].timestamp);
  const daily = span > 36 * 3600 * 1000;
  const groups = new Map<string, { at: number; phase: string; n: number; pos: number; neu: number; neg: number }>();
  for (const p of points) {
    const key = daily ? day(p.timestamp) : p.timestamp;
    const g = groups.get(key) ?? {
      at: Date.parse(p.timestamp), phase: p.auction_milestone, n: 0, pos: 0, neu: 0, neg: 0,
    };
    g.n += p.comment_volume;
    g.pos += (p.positive_pct / 100) * p.comment_volume;
    g.neu += (p.neutral_pct / 100) * p.comment_volume;
    g.neg += (p.negative_pct / 100) * p.comment_volume;
    groups.set(key, g);
  }
  const share = (part: number, n: number) =>
    n >= MIN_COMMENTS ? Math.round((part / n) * 1000) / 10 : null;
  const data = [...groups.values()].map((g) => ({
    at: g.at, phase: g.phase, volume: g.n,
    positive: share(g.pos, g.n), neutral: share(g.neu, g.n), negative: share(g.neg, g.n),
  }));
  // Pad the time axis by half a bucket each side, so the first and last bars sit
  // fully inside the plot instead of half under the Y axis or off the right edge.
  const half = (daily ? 24 * 3600 * 1000 : 15 * 60 * 1000) / 2;
  const domain: [number, number] = [data[0].at - half, data[data.length - 1].at + half];
  return { daily, data, domain };
}

export default function SentimentTimeline({ points, tone }: { points: Point[]; tone: Tone }) {
  const { daily, data, domain } = toSeries(points);
  const label = (at: number) => (daily ? day(at) : clock(at));
  const title = (at: unknown) => {
    const row = data.find((d) => d.at === at);
    if (!row) return "";
    return daily ? day(row.at) : `${dayClock(row.at)} | ${row.phase}`;
  };
  const changes = daily ? [] : data.filter((d, i) => i === 0 || d.phase !== data[i - 1].phase);

  return (
    <Panel title="Sentiment timeline"
      note={`Share of comments by tone, ${daily ? "per day" : "every 15 minutes"} (IST). Periods under ${MIN_COMMENTS} comments are skipped.`}>
      {!data.length ? <p className="py-12 text-center text-sm text-muted">No comments in this window yet.</p> : (
        <>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data} syncId="timeline" margin={{ top: 20, right: 16, bottom: 0, left: 0 }}>
                <CartesianGrid stroke="#1c1c1f" vertical={false} />
                <XAxis dataKey="at" type="number" scale="time" domain={domain}
                  tickFormatter={label} {...AXIS} />
                <YAxis domain={[0, 100]} unit="%" width={Y_AXIS_WIDTH} {...AXIS} />
                <Tooltip contentStyle={TOOLTIP} labelFormatter={title} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                {changes.map((c) => (
                  <ReferenceLine key={c.at} x={c.at} stroke="#d4af37" strokeOpacity={0.5}
                    label={{ value: c.phase, position: "top", fill: "#d4af37", fontSize: 11 }} />
                ))}
                {SERIES.map((s) => (
                  <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color}
                    strokeDasharray={s.dash} strokeWidth={tone === s.key ? 3 : 2}
                    strokeOpacity={tone === "all" || tone === s.key ? 1 : 0.25}
                    dot={false} connectNulls unit="%" isAnimationActive={false} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-3 text-xs text-muted">Comment volume</p>
          <div className="h-24">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data} syncId="timeline" margin={{ top: 4, right: 16, bottom: 0, left: 0 }}>
                <XAxis dataKey="at" type="number" scale="time" domain={domain} hide />
                <YAxis allowDecimals={false} width={Y_AXIS_WIDTH} {...AXIS} />
                <Tooltip contentStyle={TOOLTIP} labelFormatter={title} cursor={{ fill: "#27272a" }} />
                <Bar dataKey="volume" name="Comments" fill="#d4af37" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </Panel>
  );
}
