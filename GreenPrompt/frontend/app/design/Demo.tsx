"use client";

import { useState } from "react";
import ChartFrame from "@/components/charts/ChartFrame";
import ParetoChart from "@/components/charts/ParetoChart";
import CopyButton from "@/components/ui/CopyButton";
import DataTable from "@/components/ui/DataTable";
import { NumberField, Segmented, Select, Slider } from "@/components/ui/Controls";
import { joules, pct } from "@/lib/format";
import { models } from "@/lib/registry";
import { pareto } from "@/lib/select";

export default function Demo() {
  const [seg, setSeg] = useState<"a" | "b" | "c">("a");
  const [v, setV] = useState(220);
  const [m, setM] = useState(models[0].id);
  const [n, setN] = useState(480);
  const rows = models.map((x) => ({ ...x.tasks.pooled, id: x.id, label: x.label, moe: x.moe }));
  const front = pareto(rows.map((r) => ({ id: r.id, accuracy: r.accuracy, ec: r.energy_per_correct_j })));

  return (
    <div className="space-y-10">
      <div className="grid gap-6 md:grid-cols-2">
        <div className="panel space-y-5 p-5">
          <Segmented
            label="Demo"
            value={seg}
            onChange={setSeg}
            options={[
              { value: "a", label: "Maths" },
              { value: "b", label: "Knowledge" },
              { value: "c", label: "Code" },
            ]}
          />
          <Slider label="Answer length" value={v} min={16} max={1024} onChange={setV} format={(x) => `${x} tokens`} hint="Measured mean: 226 tokens" />
          <div className="grid grid-cols-2 gap-4">
            <Select label="Model" value={m} onChange={setM} options={models.map((x) => ({ value: x.id, label: x.label }))} />
            <NumberField label="Grid intensity" value={n} onChange={setN} suffix="g/kWh" />
          </div>
          <CopyButton text="Answer with the shortest span from the context only." />
        </div>
        <div className="panel p-2">
          <DataTable
            dense
            rows={rows.slice(0, 6)}
            rowKey={(r) => r.id}
            initialSort={{ key: "ec", dir: "asc" }}
            columns={[
              { key: "label", header: "Model", render: (r) => <span className="font-medium text-ink">{r.label}</span> },
              { key: "acc", header: "Accuracy", numeric: true, sortValue: (r) => r.accuracy, render: (r) => pct(r.accuracy, 1) },
              { key: "ec", header: "J / correct", numeric: true, sortValue: (r) => r.energy_per_correct_j, render: (r) => joules(r.energy_per_correct_j) },
            ]}
          />
        </div>
      </div>
      <ChartFrame
        title="Accuracy against energy per correct answer"
        subtitle="All four tasks pooled. Dashed line: efficient front."
        legend={[
          { label: "Dense", swatch: "dense", mark: "circle" },
          { label: "Mixture of experts", swatch: "moe", mark: "triangle" },
          { label: "Efficient front", swatch: "ink-3", mark: "dash" },
        ]}
        table={<p className="text-sm text-ink-2">Table view goes here.</p>}
        height={380}
      >
        <ParetoChart points={rows.map((r) => ({ id: r.id, label: r.label, moe: r.moe, accuracy: r.accuracy, ec: r.energy_per_correct_j, pareto: front.has(r.id) }))} />
      </ChartFrame>
    </div>
  );
}
