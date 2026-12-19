"use client";

import { CartesianGrid, ComposedChart, Line, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { requestEnergy } from "@/lib/energy";
import { joules, signedPct } from "@/lib/format";
import { models, registry, TASK_IDS } from "@/lib/registry";

interface P {
  key: string;
  label: string;
  task: string;
  moe: boolean;
  measured: number;
  predicted: number;
  err: number;
}

function Shape({ cx = 0, cy = 0, payload }: { cx?: number; cy?: number; payload?: P }) {
  if (!payload) return null;
  const r = 5;
  return payload.moe ? (
    <path d={`M${cx} ${cy - r - 1} L${cx + r} ${cy + r - 1} L${cx - r} ${cy + r - 1} Z`} className="fill-moe stroke-surface" strokeWidth={1.5} />
  ) : (
    <circle cx={cx} cy={cy} r={r} className="fill-dense stroke-surface" strokeWidth={1.5} />
  );
}

export default function ValidationChart() {
  const pts: P[] = models.flatMap((m) =>
    TASK_IDS.map((t) => {
      const x = m.tasks[t];
      const pred = requestEnergy(m.coefficients, x.input_tokens_mean, x.output_tokens_mean).total;
      return {
        key: `${m.id}-${t}`,
        label: m.label,
        task: registry.tasks[t].benchmark,
        moe: m.moe,
        measured: x.energy_per_request_j,
        predicted: pred,
        err: (pred / x.energy_per_request_j - 1) * 100,
      };
    })
  );
  const errs = pts.map((p) => Math.abs(p.err)).sort((a, b) => a - b);
  const median = (errs[27] + errs[28]) / 2;
  const max = Math.max(...pts.map((p) => p.measured)) * 1.05;
  return (
    <ChartFrame
      title="The energy model against measured energy"
      subtitle={`Each point is one model on one task (14 × 4): measured mean energy per request against the model's prediction at the mean token counts. Median absolute error ${median.toFixed(1)}%, worst ${errs[errs.length - 1].toFixed(0)}%.`}
      legend={[
        { label: "Dense", swatch: "dense", mark: "circle" },
        { label: "Mixture of experts", swatch: "moe", mark: "triangle" },
        { label: "Perfect agreement", swatch: "ink-3", mark: "dash" },
      ]}
      height={360}
      table={
        <DataTable
          dense
          rows={pts}
          rowKey={(p) => p.key}
          initialSort={{ key: "err", dir: "asc" }}
          columns={[
            { key: "m", header: "Model", render: (p) => p.label },
            { key: "t", header: "Task", render: (p) => p.task },
            { key: "me", header: "Measured", numeric: true, sortValue: (p) => p.measured, render: (p) => joules(p.measured) },
            { key: "pr", header: "Predicted", numeric: true, sortValue: (p) => p.predicted, render: (p) => joules(p.predicted) },
            { key: "err", header: "Error", numeric: true, sortValue: (p) => p.err, render: (p) => signedPct(p.err, 1) },
          ]}
        />
      }
      source={<SourceNote dataset="p2-model-task">Coefficients fitted on calibration blocks only; benchmark energies measured separately (Paper 2)</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart margin={{ top: 10, right: 24, bottom: 28, left: 8 }}>
          <CartesianGrid />
          <XAxis type="number" dataKey="measured" domain={[0, Math.ceil(max / 250) * 250]} ticks={Array.from({ length: Math.ceil(max / 250) + 1 }, (_, i) => i * 250)} tickFormatter={(v) => `${v}`} label={{ value: "Measured J per request", position: "insideBottom", offset: -16 }} tickLine={false} />
          <YAxis type="number" dataKey="predicted" domain={[0, Math.ceil(max / 250) * 250]} ticks={Array.from({ length: Math.ceil(max / 250) + 1 }, (_, i) => i * 250)} width={52} tickLine={false} axisLine={false} label={{ value: "Predicted J", angle: -90, position: "insideLeft", offset: 4, style: { textAnchor: "middle" } }} />
          <Line data={[{ measured: 0, predicted: 0 }, { measured: max, predicted: max }]} dataKey="predicted" stroke="rgb(var(--ink-3))" strokeDasharray="4 3" dot={false} activeDot={false} isAnimationActive={false} />
          <Scatter data={pts} shape={<Shape />} isAnimationActive={false} />
          <Tooltip
            cursor={false}
            content={({ active, payload }) => {
              const p = active && payload?.length ? (payload[0].payload as P) : null;
              if (!p || !("err" in p)) return null;
              return <TooltipCard title={`${p.label} · ${p.task}`} rows={[["Measured", joules(p.measured)], ["Predicted", joules(p.predicted)], ["Error", signedPct(p.err, 1)]]} />;
            }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
