"use client";

import {
  CartesianGrid,
  ComposedChart,
  ErrorBar,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import Badge from "@/components/ui/Badge";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { joules, pp } from "@/lib/format";
import { registry } from "@/lib/registry";

export const POLICY_LABELS: Record<string, string> = {
  always_large: "Always most accurate",
  always_small: "Always smallest",
  catalogue_gmes: "Catalogue score pick",
  dgmes: "DGMES (old platform)",
  task_smallest_adequate: "Task-aware smallest adequate",
  cascade: "Agreement cascade",
  cascade_two_cheapest_exploratory: "Cascade, two cheapest",
  oracle: "Oracle (bound)",
};

interface P {
  key: string;
  label: string;
  x: number;
  y: number;
  ex: [number, number];
  ey: [number, number];
  energy: number;
  guard: boolean;
}

function Shape({ cx = 0, cy = 0, payload }: { cx?: number; cy?: number; payload?: P }) {
  if (!payload) return null;
  const right = payload.x < 20;
  const hide = payload.key === "catalogue_gmes"; // identical to always-large
  return (
    <g>
      <circle cx={cx} cy={cy} r={6} className={payload.key === "oracle" ? "fill-surface stroke-ink-3" : "fill-accent stroke-surface"} strokeWidth={2} strokeDasharray={payload.key === "oracle" ? "2 2" : undefined} />
      {!hide && (
        <text
          x={right ? cx + 10 : cx - 10}
          y={cy - 8}
          textAnchor={right ? "start" : "end"}
          className="fill-ink-2 text-[11px]"
          style={{ paintOrder: "stroke", stroke: "rgb(var(--surface))", strokeWidth: 3 }}
        >
          {payload.label}
          {payload.key === "always_large" ? " = catalogue pick" : ""}
        </text>
      )}
    </g>
  );
}

export default function PoliciesChart() {
  const pts: P[] = registry.paper2.policies.map((p) => ({
    key: p.policy,
    label: POLICY_LABELS[p.policy] ?? p.policy,
    x: p.saving_vs_large * 100,
    y: p.d_acc_pp,
    ex: [(p.saving_vs_large - p.saving_lo) * 100, (p.saving_hi - p.saving_vs_large) * 100],
    ey: [p.d_acc_pp - p.d_acc_lo, p.d_acc_hi - p.d_acc_pp],
    energy: p.energy_J_per_item,
    guard: p.guard_pass,
  }));
  return (
    <ChartFrame
      title="Selection policies on held-out items"
      subtitle="Energy saving and accuracy change against always using the most accurate model (gemma4:26b), on the 400-item test half, with 95% CIs. The shaded band lies outside the preregistered guard (accuracy CI lower bound below −5 pp)."
      height={400}
      table={
        <DataTable
          dense
          rows={pts}
          rowKey={(p) => p.key}
          initialSort={{ key: "x", dir: "desc" }}
          columns={[
            { key: "l", header: "Policy", render: (p) => p.label },
            { key: "e", header: "J / item", numeric: true, sortValue: (p) => p.energy, render: (p) => joules(p.energy) },
            { key: "x", header: "Saving", numeric: true, sortValue: (p) => p.x, render: (p) => `${p.x.toFixed(1)}% (${(p.x - p.ex[0]).toFixed(0)} to ${(p.x + p.ex[1]).toFixed(0)})` },
            { key: "y", header: "Accuracy", numeric: true, sortValue: (p) => p.y, render: (p) => pp(p.y, 1) },
            { key: "g", header: "Guard", render: (p) => (p.guard ? <Badge tone="good">pass</Badge> : <Badge tone="bad">fail</Badge>) },
          ]}
        />
      }
      source={<SourceNote dataset="p2-policies">Paper 2, Section 4.7 and hypothesis H6</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart margin={{ top: 20, right: 30, bottom: 28, left: 8 }}>
          <CartesianGrid />
          <ReferenceArea y1={-25} y2={-5} fill="rgb(var(--bad))" fillOpacity={0.06} ifOverflow="hidden" />
          <ReferenceLine y={0} stroke="rgb(var(--axis))" />
          <ReferenceLine x={0} stroke="rgb(var(--axis))" />
          <XAxis type="number" dataKey="x" domain={[-190, 70]} ticks={[-175, -125, -75, -25, 0, 25, 50]} tickFormatter={(v) => `${v}%`} label={{ value: "Energy saving vs always most accurate", position: "insideBottom", offset: -16 }} tickLine={false} />
          <YAxis type="number" dataKey="y" domain={[-22, 12]} ticks={[-20, -15, -10, -5, 0, 5, 10]} tickFormatter={(v) => `${v} pp`} width={58} tickLine={false} axisLine={false} />
          <Scatter data={pts} shape={<Shape />} isAnimationActive={false}>
            <ErrorBar dataKey="ex" direction="x" width={0} stroke="rgb(var(--ink-3))" strokeWidth={1.2} />
            <ErrorBar dataKey="ey" direction="y" width={0} stroke="rgb(var(--ink-3))" strokeWidth={1.2} />
          </Scatter>
          <Tooltip
            cursor={false}
            content={({ active, payload }) => {
              const p = active && payload?.length ? (payload[0].payload as P) : null;
              if (!p) return null;
              return (
                <TooltipCard
                  title={p.label}
                  rows={[
                    ["Energy per item", joules(p.energy)],
                    ["Saving", `${p.x.toFixed(1)}%`],
                    ["Accuracy change", pp(p.y, 1)],
                    ["Accuracy guard", p.guard ? "passed" : "failed"],
                  ]}
                />
              );
            }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
