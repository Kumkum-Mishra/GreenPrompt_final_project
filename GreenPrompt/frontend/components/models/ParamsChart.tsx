"use client";

import { useState } from "react";
import { CartesianGrid, ComposedChart, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import { Segmented } from "@/components/ui/Controls";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { sig } from "@/lib/format";
import { models, registry } from "@/lib/registry";

interface P {
  label: string;
  moe: boolean;
  x: number;
  cd: number;
  lo: number;
  hi: number;
}

function Shape({ cx = 0, cy = 0, payload }: { cx?: number; cy?: number; payload?: P }) {
  if (!payload) return null;
  const r = 6;
  return (
    <g>
      {payload.moe ? (
        <path d={`M${cx} ${cy - r - 1} L${cx + r + 0.5} ${cy + r - 1} L${cx - r - 0.5} ${cy + r - 1} Z`} className="fill-moe stroke-surface" strokeWidth={2} />
      ) : (
        <circle cx={cx} cy={cy} r={r} className="fill-dense stroke-surface" strokeWidth={2} />
      )}
      {(payload.moe || payload.cd > 3) && (
        <text
          x={payload.x >= 20 ? cx - 10 : cx + 9}
          y={payload.moe ? cy - 10 : cy + 4}
          textAnchor={payload.x >= 20 ? "end" : "start"}
          className="fill-ink-2 text-[11px]"
          style={{ paintOrder: "stroke", stroke: "rgb(var(--surface))", strokeWidth: 3 }}
        >
          {payload.label}
        </text>
      )}
    </g>
  );
}

export default function ParamsChart() {
  const [axis, setAxis] = useState<"active" | "total">("active");
  const pts: P[] = models.map((m) => ({
    label: m.label,
    moe: m.moe,
    x: axis === "active" ? m.active_params_b : m.total_params_b,
    cd: m.coefficients.c_d[0],
    lo: m.coefficients.c_d[1],
    hi: m.coefficients.c_d[2],
  }));
  const rho = registry.paper2.hypotheses.find((h) => h.id === "H4")?.statistic;
  return (
    <ChartFrame
      title="Energy per output token against model size"
      subtitle={`Per-token energy follows active parameters (${rho}). Switch to total parameters to see the two mixture-of-experts models fall far below the trend.`}
      legend={[
        { label: "Dense", swatch: "dense", mark: "circle" },
        { label: "Mixture of experts", swatch: "moe", mark: "triangle" },
      ]}
      controls={
        <Segmented
          size="sm"
          label="Size axis"
          value={axis}
          onChange={setAxis}
          options={[
            { value: "active", label: "Active" },
            { value: "total", label: "Total" },
          ]}
        />
      }
      table={
        <DataTable
          dense
          rows={pts}
          rowKey={(p) => p.label}
          initialSort={{ key: "x", dir: "asc" }}
          columns={[
            { key: "m", header: "Model", render: (p) => p.label },
            { key: "x", header: `${axis} params (B)`, numeric: true, sortValue: (p) => p.x, render: (p) => sig(p.x, 3) },
            { key: "cd", header: "J / output token", numeric: true, sortValue: (p) => p.cd, render: (p) => sig(p.cd, 3) },
            { key: "ci", header: "95% CI", numeric: true, render: (p) => `${sig(p.lo, 2)}–${sig(p.hi, 2)}` },
          ]}
        />
      }
      source={<SourceNote dataset="p2-coefficients">Paper 2, energy coefficients (18 calibration blocks per model)</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart margin={{ top: 16, right: 24, bottom: 28, left: 8 }}>
          <CartesianGrid vertical={false} />
          <XAxis
            type="number"
            dataKey="x"
            scale="log"
            domain={[2.5, axis === "active" ? 40 : 40]}
            ticks={[3, 5, 10, 20, 30]}
            label={{ value: `${axis === "active" ? "Active" : "Total"} parameters (billions, log scale)`, position: "insideBottom", offset: -16 }}
            tickLine={false}
            allowDataOverflow
          />
          <YAxis type="number" dataKey="cd" width={56} tickLine={false} axisLine={false} tickFormatter={(v) => `${v} J`} domain={[0, "auto"]} />
          <Scatter data={pts} shape={<Shape />} isAnimationActive={false} />
          <Tooltip
            cursor={false}
            content={({ active, payload }) => {
              const p = active && payload?.length ? (payload[0].payload as P) : null;
              if (!p) return null;
              return (
                <TooltipCard
                  title={p.label}
                  rows={[
                    [`${axis} params`, `${sig(p.x, 3)} B`],
                    ["J per output token", sig(p.cd, 3)],
                    ["95% CI", `${sig(p.lo, 2)}–${sig(p.hi, 2)}`],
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
