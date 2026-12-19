"use client";

import ChartFrame from "@/components/charts/ChartFrame";
import ParetoChart from "@/components/charts/ParetoChart";
import SourceNote from "@/components/ui/SourceNote";
import { joules } from "@/lib/format";
import { models } from "@/lib/registry";
import { pareto } from "@/lib/select";

export default function HomePareto() {
  const rows = models.map((m) => ({ id: m.id, label: m.label, moe: m.moe, accuracy: m.tasks.pooled.accuracy, ec: m.tasks.pooled.energy_per_correct_j, er: m.tasks.pooled.energy_per_request_j }));
  const front = pareto(rows);
  return (
    <ChartFrame
      title="All four tasks pooled"
      legend={[
        { label: "Dense", swatch: "dense", mark: "circle" },
        { label: "Mixture of experts", swatch: "moe", mark: "triangle" },
        { label: "Efficient front", swatch: "ink-3", mark: "dash" },
      ]}
      height={380}
      source={<SourceNote dataset="p2-model-task">Paper 2</SourceNote>}
    >
      <ParetoChart points={rows.map((r) => ({ ...r, pareto: front.has(r.id), extra: [["J per request", joules(r.er)]] }))} />
    </ChartFrame>
  );
}
