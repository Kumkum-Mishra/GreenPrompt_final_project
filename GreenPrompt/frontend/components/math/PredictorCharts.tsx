"use client";

import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { joules, sig } from "@/lib/format";
import { registry } from "@/lib/registry";

const SPEC_LABEL: Record<string, string> = {
  M1: "Input tokens",
  M3: "Green Carbon Score",
  M2: "Input + style + task",
  M6: "Output tokens",
  M4: "Input + output tokens",
};

/** Paper 1, E2: what predicts the energy of a request? */
export function PredictorChart() {
  const order = ["M1", "M3", "M2", "M6", "M4"];
  const rows = order.map((spec) => {
    const get = (model: string) => registry.paper1.predictors.find((p) => p.spec === spec && p.model === model)!;
    return { spec, label: SPEC_LABEL[spec], llama: get("llama3.2:3b").cv_r2, mistral: get("mistral:7b").cv_r2 };
  });
  return (
    <ChartFrame
      title="What predicts the energy of a request"
      subtitle="Cross-validated R² over 300 varied prompts per model. The old platform's Green Carbon Score explains 5–7% of the variation; the number of output tokens explains 99.9%."
      legend={[
        { label: "llama3.2:3b", swatch: "dense", mark: "square" },
        { label: "mistral:7b", swatch: "moe", mark: "square" },
      ]}
      height={300}
      table={
        <DataTable
          dense
          rows={rows}
          rowKey={(r) => r.spec}
          columns={[
            { key: "p", header: "Predictor", render: (r) => r.label },
            { key: "l", header: "llama3.2:3b", numeric: true, render: (r) => sig(Math.max(r.llama, 0), 3) },
            { key: "m", header: "mistral:7b", numeric: true, render: (r) => sig(Math.max(r.mistral, 0), 3) },
          ]}
        />
      }
      source={<SourceNote dataset="p1-e2">Paper 1, experiment E2 (10-fold cross-validation, 5 repeats)</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ top: 0, right: 48, bottom: 8, left: 8 }} barGap={2} barCategoryGap={10}>
          <CartesianGrid horizontal={false} />
          <XAxis type="number" domain={[0, 1]} tickFormatter={(v) => v.toFixed(1)} tickLine={false} />
          <YAxis type="category" dataKey="label" width={140} tickLine={false} axisLine={false} interval={0} />
          {(["llama", "mistral"] as const).map((k) => (
            <Bar key={k} dataKey={(r: (typeof rows)[number]) => Math.max(r[k], 0)} name={k} radius={[0, 3, 3, 0]} isAnimationActive={false}>
              {rows.map((r) => (
                <Cell key={r.spec} className={k === "llama" ? "fill-dense" : "fill-moe"} />
              ))}
              <LabelList position="right" formatter={(v: number) => v.toFixed(2)} className="fill-ink-2 text-[10px]" />
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

type GP = { model: string; gcs: number; t_out: number; energy_j: number };

function Dot({ cx = 0, cy = 0, payload }: { cx?: number; cy?: number; payload?: GP }) {
  if (!payload) return null;
  return <circle cx={cx} cy={cy} r={2.6} className={payload.model.startsWith("llama") ? "fill-dense" : "fill-moe"} fillOpacity={0.7} />;
}

export function GcsScatter({ x }: { x: "gcs" | "t_out" }) {
  const pts = registry.paper1.gcs_scatter as GP[];
  const isG = x === "gcs";
  return (
    <ChartFrame
      title={isG ? "Energy against the Green Carbon Score" : "Energy against output tokens"}
      subtitle={isG ? "No usable relation: among prompts with similar scores (each tenth of the score range), energy differs 6–52×." : "Almost a straight line per model; the slope is c_d."}
      legend={[
        { label: "llama3.2:3b", swatch: "dense", mark: "circle" },
        { label: "mistral:7b", swatch: "moe", mark: "circle" },
      ]}
      height={260}
      source={<SourceNote dataset="p1-e2">Paper 1, E2: 600 measured requests</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 8, right: 16, bottom: 26, left: 4 }}>
          <CartesianGrid />
          <XAxis
            type="number"
            dataKey={x}
            tickLine={false}
            tickFormatter={(v) => (isG ? Number(v).toExponential(0) : `${v}`)}
            label={{ value: isG ? "GCS (unitless)" : "Output tokens", position: "insideBottom", offset: -14 }}
          />
          <YAxis type="number" dataKey="energy_j" width={48} tickLine={false} axisLine={false} tickFormatter={(v) => `${v}`} label={{ value: "J", angle: 0, position: "insideTopLeft", offset: 0 }} />
          <Scatter data={pts} shape={<Dot />} isAnimationActive={false} />
          <Tooltip
            cursor={false}
            content={({ active, payload }) => {
              const p = active && payload?.length ? (payload[0].payload as GP) : null;
              if (!p) return null;
              return <TooltipCard title={p.model} rows={[["GCS", p.gcs.toExponential(2)], ["Output tokens", String(Math.round(p.t_out))], ["Energy", joules(p.energy_j)]]} />;
            }}
          />
        </ScatterChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

export function RatioChart() {
  const rows = [...registry.models].map((m) => ({ label: m.label, moe: m.moe, r: m.coefficients.cd_over_cp })).sort((a, b) => a.r - b.r);
  return (
    <ChartFrame
      title="How much more an output token costs than an input token"
      subtitle="c_d / c_p at each model's mean context. Prefill processes the prompt in parallel; decoding generates one token at a time."
      height={380}
      legend={[
        { label: "Dense", swatch: "dense", mark: "square" },
        { label: "Mixture of experts", swatch: "moe", mark: "square" },
      ]}
      table={
        <DataTable dense rows={rows} rowKey={(r) => r.label} columns={[{ key: "m", header: "Model", render: (r) => r.label }, { key: "r", header: "c_d / c_p", numeric: true, render: (r) => `${r.r.toFixed(1)}×` }]} />
      }
      source={<SourceNote dataset="p2-coefficients">Paper 2, energy coefficients</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ top: 0, right: 44, bottom: 4, left: 8 }} barCategoryGap={4}>
          <CartesianGrid horizontal={false} />
          <XAxis type="number" tickLine={false} tickFormatter={(v) => `${v}×`} domain={[0, 45]} />
          <YAxis type="category" dataKey="label" width={130} tickLine={false} axisLine={false} interval={0} />
          <Bar dataKey="r" radius={[0, 3, 3, 0]} isAnimationActive={false}>
            {rows.map((r) => (
              <Cell key={r.label} className={r.moe ? "fill-moe" : "fill-dense"} />
            ))}
            <LabelList dataKey="r" position="right" formatter={(v: number) => `${v.toFixed(0)}×`} className="fill-ink-2 text-[11px]" />
          </Bar>
          <Tooltip cursor={{ fill: "rgb(var(--ink) / 0.04)" }} content={({ active, payload }) => (active && payload?.length ? <TooltipCard title={(payload[0].payload as (typeof rows)[number]).label} rows={[["c_d / c_p", `${(payload[0].payload as (typeof rows)[number]).r.toFixed(1)}×`]]} /> : null)} />
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
