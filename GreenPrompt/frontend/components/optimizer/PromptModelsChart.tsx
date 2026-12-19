"use client";

import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import { Segmented } from "@/components/ui/Controls";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { requestEnergy } from "@/lib/energy";
import { int, joules, pct } from "@/lib/format";
import { models } from "@/lib/registry";
import type { TaskKey } from "@/types/research";

/** Energy of this prompt on all 14 models, from each model's coefficients and measured answer length. */
export default function PromptModelsChart({
  promptTokens,
  task,
  fixedOutput,
  selected,
  onSelect,
}: {
  promptTokens: number;
  task: TaskKey | null;
  fixedOutput: number | null;
  selected: string;
  onSelect: (id: string) => void;
}) {
  const key: TaskKey = task ?? "pooled";
  const [metric, setMetric] = useState<"request" | "correct">("request");
  const canCorrect = task !== null;
  const rows = models
    .map((m) => {
      const tOut = fixedOutput ?? m.tasks[key].output_tokens_mean;
      const e = requestEnergy(m.coefficients, promptTokens, tOut).total;
      const acc = m.tasks[key].accuracy;
      return { id: m.id, label: m.label, moe: m.moe, tOut, e, acc, ec: e / acc };
    })
    .map((r) => ({ ...r, v: metric === "correct" && canCorrect ? r.ec : r.e }))
    .sort((a, b) => a.v - b.v);

  return (
    <ChartFrame
      title="This prompt on every measured model"
      subtitle={
        fixedOutput
          ? `Same answer length (${int(fixedOutput)} tokens) for every model, so only the per-token costs differ.`
          : `Each model's own measured answer length for ${task ? "this task" : "the pooled benchmarks"}: verbose models pay twice. Click a bar to select the model.`
      }
      height={430}
      legend={[
        { label: "Dense", swatch: "dense", mark: "square" },
        { label: "Mixture of experts", swatch: "moe", mark: "square" },
      ]}
      controls={
        canCorrect ? (
          <Segmented
            size="sm"
            label="Metric"
            value={metric}
            onChange={setMetric}
            options={[
              { value: "request", label: "Per request" },
              { value: "correct", label: "Per correct" },
            ]}
          />
        ) : undefined
      }
      table={
        <DataTable
          dense
          rows={rows}
          rowKey={(r) => r.id}
          initialSort={{ key: "e", dir: "asc" }}
          columns={[
            { key: "m", header: "Model", render: (r) => r.label },
            { key: "t", header: "Answer tokens", numeric: true, sortValue: (r) => r.tOut, render: (r) => int(r.tOut) },
            { key: "e", header: "J / request", numeric: true, sortValue: (r) => r.e, render: (r) => joules(r.e) },
            ...(canCorrect
              ? [
                  { key: "a", header: "Accuracy", numeric: true, sortValue: (r: (typeof rows)[number]) => r.acc, render: (r: (typeof rows)[number]) => pct(r.acc, 1) },
                  { key: "c", header: "J / correct", numeric: true, sortValue: (r: (typeof rows)[number]) => r.ec, render: (r: (typeof rows)[number]) => joules(r.ec) },
                ]
              : []),
          ]}
        />
      }
      source={<SourceNote dataset="p2-coefficients">Energy model and answer lengths from Paper 2</SourceNote>}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 56, bottom: 4, left: 8 }} barCategoryGap={4}>
          <CartesianGrid horizontal={false} />
          <XAxis type="number" tickLine={false} tickFormatter={(v) => `${v} J`} />
          <YAxis type="category" dataKey="label" width={130} tickLine={false} axisLine={false} interval={0} />
          <Bar dataKey="v" radius={[0, 4, 4, 0]} isAnimationActive={false} onClick={(d: { id?: string }) => d.id && onSelect(d.id)} className="cursor-pointer">
            {rows.map((r) => (
              <Cell
                key={r.id}
                className={r.moe ? "fill-moe" : "fill-dense"}
                fillOpacity={r.id === selected ? 1 : 0.55}
                stroke={r.id === selected ? "rgb(var(--ink))" : "none"}
                strokeWidth={1.5}
              />
            ))}
            <LabelList dataKey="v" position="right" formatter={(v: number) => joules(v)} className="fill-ink-2 text-[11px]" />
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
                    ["Answer length", `${int(r.tOut)} tokens`],
                    ["Energy per request", joules(r.e)],
                    ...(canCorrect ? ([["Accuracy", pct(r.acc, 1)], ["Energy per correct", joules(r.ec)]] as [string, string][]) : []),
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
