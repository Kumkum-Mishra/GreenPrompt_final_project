"use client";

import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { int, joules, sig } from "@/lib/format";
import { models, registry } from "@/lib/registry";

/** Answer length per model: why a per-token label is not a per-answer label. */
export default function VerbosityChart() {
  const rows = [...models]
    .map((m) => ({
      label: m.label,
      moe: m.moe,
      tout: m.tasks.pooled.output_tokens_mean,
      cd: m.coefficients.c_d[0],
      ec: m.tasks.pooled.energy_per_correct_j,
    }))
    .sort((a, b) => a.tout - b.tout);
  const h3 = registry.paper2.hypotheses.find((h) => h.id === "H3");
  return (
    <ChartFrame
      title="Answer length per model"
      subtitle={`Mean output tokens over all 800 items. Verbose models pay for every extra token, so ranking by energy per token and by energy per answer disagree (${h3?.statistic}).`}
      height={420}
      legend={[
        { label: "Dense", swatch: "dense", mark: "square" },
        { label: "Mixture of experts", swatch: "moe", mark: "square" },
      ]}
      table={
        <DataTable
          dense
          rows={rows}
          rowKey={(r) => r.label}
          initialSort={{ key: "t", dir: "asc" }}
          columns={[
            { key: "m", header: "Model", render: (r) => r.label },
            { key: "t", header: "Answer tokens", numeric: true, sortValue: (r) => r.tout, render: (r) => int(r.tout) },
            { key: "cd", header: "J / token", numeric: true, sortValue: (r) => r.cd, render: (r) => sig(r.cd, 2) },
            { key: "ec", header: "J / correct", numeric: true, sortValue: (r) => r.ec, render: (r) => joules(r.ec) },
          ]}
        />
      }
      source={<SourceNote dataset="p2-model-task">Paper 2, hypothesis H3</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 48, bottom: 8, left: 8 }} barCategoryGap={4}>
          <CartesianGrid horizontal={false} />
          <XAxis type="number" tickLine={false} tickFormatter={(v) => `${v}`} />
          <YAxis type="category" dataKey="label" width={130} tickLine={false} axisLine={false} interval={0} />
          <Bar dataKey="tout" radius={[0, 4, 4, 0]} isAnimationActive={false}>
            {rows.map((r) => (
              <Cell key={r.label} className={r.moe ? "fill-moe" : "fill-dense"} />
            ))}
            <LabelList dataKey="tout" position="right" formatter={(v: number) => int(v)} className="fill-ink-2 text-[11px]" />
          </Bar>
          <Tooltip
            cursor={{ fill: "rgb(var(--ink) / 0.04)" }}
            content={({ active, payload }) => {
              const r = active && payload?.length ? (payload[0].payload as (typeof rows)[number]) : null;
              if (!r) return null;
              return (
                <TooltipCard
                  title={r.label}
                  rows={[
                    ["Answer length", `${int(r.tout)} tokens`],
                    ["J per output token", sig(r.cd, 2)],
                    ["J per correct answer", joules(r.ec)],
                  ]}
                />
              );
            }}
          />
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
