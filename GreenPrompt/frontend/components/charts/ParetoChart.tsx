"use client";

import {
  CartesianGrid,
  Line,
  ComposedChart,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { joules, pct } from "@/lib/format";
import { TooltipCard } from "./ChartTooltip";

export interface ParetoPoint {
  id: string;
  label: string;
  moe: boolean;
  accuracy: number;
  ec: number; // energy per correct answer, J
  pareto?: boolean;
  recommended?: boolean;
  dimmed?: boolean;
  extra?: [string, string][];
  labelLeft?: boolean;
}

interface ShapeProps {
  cx?: number;
  cy?: number;
  payload?: ParetoPoint;
}

function PointShape({ cx = 0, cy = 0, payload }: ShapeProps) {
  if (!payload) return null;
  const { moe, recommended, dimmed, pareto, label } = payload;
  const r = 6.5;
  const cls = moe ? "fill-moe" : "fill-dense";
  const showLabel = pareto || recommended;
  const right = !payload.labelLeft;
  return (
    <g opacity={dimmed ? 0.35 : 1}>
      {recommended && <circle cx={cx} cy={cy} r={r + 5} className="fill-none stroke-accent" strokeWidth={2} />}
      {moe ? (
        <path
          d={`M${cx} ${cy - r - 1} L${cx + r + 0.5} ${cy + r - 1} L${cx - r - 0.5} ${cy + r - 1} Z`}
          className={`${cls} stroke-surface`}
          strokeWidth={2}
        />
      ) : (
        <circle cx={cx} cy={cy} r={r} className={`${cls} stroke-surface`} strokeWidth={2} />
      )}
      {showLabel && (
        <text
          x={right ? cx + 11 : cx - 11}
          y={cy + 4}
          textAnchor={right ? "start" : "end"}
          className="fill-ink-2 text-[11px] font-medium"
          style={{ paintOrder: "stroke", stroke: "rgb(var(--surface))", strokeWidth: 3 }}
        >
          {label}
        </text>
      )}
    </g>
  );
}

export default function ParetoChart({
  points,
  yDomain,
  xLabel = "Energy per correct answer (J)",
}: {
  points: ParetoPoint[];
  yDomain?: [number, number];
  xLabel?: string;
}) {
  const front = points.filter((p) => p.pareto).sort((a, b) => a.ec - b.ec);
  const accs = points.map((p) => p.accuracy);
  const lo = yDomain?.[0] ?? Math.max(0, Math.floor((Math.min(...accs) - 0.03) * 20) / 20);
  const hi = yDomain?.[1] ?? Math.min(1, Math.ceil((Math.max(...accs) + 0.02) * 20) / 20);
  const maxE = Math.max(...points.map((p) => p.ec));

  return (
    <ResponsiveContainer width="100%" height="100%">
      <ComposedChart margin={{ top: 16, right: 28, bottom: 28, left: 8 }}>
        <CartesianGrid strokeDasharray="0" vertical={false} />
        <XAxis
          type="number"
          dataKey="ec"
          domain={[0, Math.ceil((maxE * 1.08) / 100) * 100]}
          tickFormatter={(v) => `${v}`}
          label={{ value: xLabel, position: "insideBottom", offset: -16 }}
          tickLine={false}
        />
        <YAxis
          type="number"
          dataKey="accuracy"
          domain={[lo, hi]}
          ticks={Array.from({ length: Math.round((hi - lo) / 0.05) + 1 }, (_, i) => +(lo + i * 0.05).toFixed(2))}
          tickFormatter={(v) => pct(v)}
          width={64}
          tickLine={false}
          axisLine={false}
          label={{ value: "Accuracy", angle: -90, position: "insideLeft", offset: 4, style: { textAnchor: "middle" } }}
        />
        <ZAxis range={[80, 80]} />
        <Line
          data={front}
          dataKey="accuracy"
          type="linear"
          stroke="rgb(var(--ink-3))"
          strokeDasharray="4 3"
          strokeWidth={1.5}
          dot={false}
          activeDot={false}
          isAnimationActive={false}
          legendType="none"
        />
        <Scatter
          data={points.map((p) => ({ ...p, labelLeft: p.labelLeft ?? p.ec > maxE * 0.72 }))}
          shape={<PointShape />}
          isAnimationActive={false}
        />
        <Tooltip
          cursor={false}
          content={({ active, payload }) => {
            const p = active && payload?.length ? (payload[0].payload as ParetoPoint) : null;
            if (!p || !("ec" in p) || !("moe" in p)) return null;
            return (
              <TooltipCard
                title={`${p.label}${p.moe ? " · MoE" : ""}`}
                rows={[
                  ["Accuracy", pct(p.accuracy, 1)],
                  ["Energy per correct", joules(p.ec)],
                  ...(p.extra ?? []),
                  ...(p.pareto ? ([["Efficient front", "yes"]] as [string, string][]) : []),
                ]}
              />
            );
          }}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
