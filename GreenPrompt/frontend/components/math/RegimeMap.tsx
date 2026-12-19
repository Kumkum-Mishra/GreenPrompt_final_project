"use client";

import { useState } from "react";
import { CartesianGrid, ErrorBar, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import { Segmented } from "@/components/ui/Controls";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { joules, pp } from "@/lib/format";
import { registry } from "@/lib/registry";
import type { E4Cell } from "@/types/research";

const SERIES = [
  { c: "I4", label: "Output control", stroke: "rgb(var(--series-1))", swatch: "dense" as const },
  { c: "I2", label: "FLAN-T5 rewriter", stroke: "rgb(var(--series-2))", swatch: "moe" as const },
  { c: "I1", label: "Filler removal", stroke: "rgb(var(--series-3))", swatch: "series-3" as const },
  { c: "I3", label: "LLMLingua-2", stroke: "rgb(var(--series-4))", swatch: "series-4" as const },
];

/** Interactive version of Paper 1, Figure 1: net saving of each intervention against prompt length. */
export default function RegimeMap() {
  const [model, setModel] = useState<"llama3.2:3b" | "mistral:7b">("mistral:7b");
  const [wl, setWl] = useState<"A" | "B">("A");
  const [metric, setMetric] = useState<"energy" | "accuracy">("energy");
  const cells = registry.paper1.e4_cells.filter((c) => c.model === model && c.workload === wl);
  const levels = Array.from(new Set(cells.map((c) => c.level))).sort((a, b) => a - b);
  const get = (lvl: number, cond: string) => cells.find((c) => c.level === lvl && c.condition === cond);
  const data = levels.map((lvl) => {
    const row: Record<string, number | [number, number] | string> = { level: lvl, name: wl === "A" ? `${lvl}` : `k = ${lvl}` };
    for (const s of SERIES) {
      const c = get(lvl, s.c);
      if (!c) continue;
      if (metric === "energy") {
        const v = (c.S_mean / c.E0_mean) * 100;
        row[s.c] = v;
        row[`${s.c}_e`] = [v - (c.S_lo / c.E0_mean) * 100, (c.S_hi / c.E0_mean) * 100 - v];
      } else {
        row[s.c] = c.d_acc * 100;
        row[`${s.c}_e`] = [(c.d_acc - c.d_acc_lo) * 100, (c.d_acc_hi - c.d_acc) * 100];
      }
    }
    return row;
  });
  const i5 = cells.find((c) => c.condition === "I5");
  const tableRows = cells.filter((c) => c.condition !== "I0").sort((a, b) => a.level - b.level || a.condition.localeCompare(b.condition));

  return (
    <ChartFrame
      title={metric === "energy" ? "Net energy saving of each intervention" : "Accuracy change of each intervention"}
      subtitle={`${wl === "A" ? "SQuAD with distractor paragraphs; x = context length in tokens" : "GSM8K with worked examples; x = number of examples"}. Net saving includes the energy of running the compressor. 95% CIs over items.`}
      legend={SERIES.map((s) => ({ label: s.label, swatch: s.swatch, mark: "line" as const }))}
      controls={
        <div className="flex flex-wrap gap-2">
          <Segmented size="sm" label="Model" value={model} onChange={setModel} options={[{ value: "llama3.2:3b", label: "llama3.2:3b" }, { value: "mistral:7b", label: "mistral:7b" }]} />
          <Segmented size="sm" label="Workload" value={wl} onChange={setWl} options={[{ value: "A", label: "SQuAD" }, { value: "B", label: "GSM8K" }]} />
          <Segmented size="sm" label="Metric" value={metric} onChange={setMetric} options={[{ value: "energy", label: "Energy" }, { value: "accuracy", label: "Accuracy" }]} />
        </div>
      }
      height={360}
      table={
        <DataTable<E4Cell>
          dense
          rows={tableRows}
          rowKey={(c) => `${c.level}-${c.condition}`}
          columns={[
            { key: "l", header: wl === "A" ? "Context" : "Examples", numeric: true, render: (c) => c.level },
            { key: "c", header: "Intervention", render: (c) => registry.paper1.interventions[c.condition] },
            { key: "s", header: "Net saving", numeric: true, render: (c) => `${joules(c.S_mean)} (${c.S_pct_of_E0.toFixed(0)}%)` },
            { key: "a", header: "Accuracy", numeric: true, render: (c) => pp(c.d_acc * 100) },
            { key: "o", header: "Δ answer tokens", numeric: true, render: (c) => c.dT_out.toFixed(1) },
          ]}
        />
      }
      source={
        <SourceNote dataset="p1-e4">
          Paper 1, experiment E4 (7,168 measured blocks).{" "}
          {i5 && `The earlier prototype rewriter (not shown) changed energy by ${i5.S_pct_of_E0.toFixed(0)}% and accuracy by ${pp(i5.d_acc * 100)} at the shortest length.`}
        </SourceNote>
      }
    >
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 12, right: 24, bottom: 24, left: 8 }}>
          <CartesianGrid vertical={false} />
          <XAxis dataKey="name" tickLine={false} label={{ value: wl === "A" ? "Context length (tokens)" : "Worked examples in the prompt", position: "insideBottom", offset: -12 }} />
          <YAxis width={56} tickLine={false} axisLine={false} tickFormatter={(v) => (metric === "energy" ? `${v}%` : `${v} pp`)} />
          <ReferenceLine y={0} stroke="rgb(var(--axis))" strokeWidth={1.5} />
          {SERIES.map((s) => (
            <Line key={s.c} dataKey={s.c} stroke={s.stroke} strokeWidth={2} dot={{ r: 4, fill: s.stroke, stroke: "rgb(var(--surface))", strokeWidth: 2 }} isAnimationActive={false} connectNulls>
              <ErrorBar dataKey={`${s.c}_e`} width={4} stroke={s.stroke} strokeOpacity={0.6} />
            </Line>
          ))}
          <Tooltip
            content={({ active, payload, label }) =>
              active && payload?.length ? (
                <TooltipCard
                  title={wl === "A" ? `${label} tokens of context` : `${label}`}
                  rows={payload.map((p) => [SERIES.find((s) => s.c === p.dataKey)?.label ?? String(p.dataKey), metric === "energy" ? `${Number(p.value).toFixed(1)}%` : pp(Number(p.value), 1)])}
                />
              ) : null
            }
          />
        </LineChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
