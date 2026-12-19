"use client";

import { useState } from "react";
import ChartFrame from "@/components/charts/ChartFrame";
import DataTable from "@/components/ui/DataTable";
import SourceNote from "@/components/ui/SourceNote";
import { joules, sig } from "@/lib/format";
import { models, registry } from "@/lib/registry";

/** Slope chart: rank by the catalogue score (left) vs rank by measured energy per correct answer (right). */
export default function RankSlope() {
  const [hover, setHover] = useState<string | null>(null);
  const byCat = [...models].sort((a, b) => b.catalogue_score - a.catalogue_score);
  const byEc = [...models].sort((a, b) => a.tasks.pooled.energy_per_correct_j - b.tasks.pooled.energy_per_correct_j);
  const rankCat = new Map(byCat.map((m, i) => [m.id, i + 1]));
  const rankEc = new Map(byEc.map((m, i) => [m.id, i + 1]));
  const h1 = registry.paper2.hypotheses.find((h) => h.id === "H1");

  const W = 640;
  const rowH = 24;
  const top = 34;
  const H = top + rowH * models.length + 8;
  const xL = 190;
  const xR = W - 190;
  const y = (r: number) => top + (r - 0.5) * rowH;

  return (
    <ChartFrame
      title="Catalogue rank against measured rank"
      subtitle={`Left: ranked by a catalogue score of price and context (the old GMES form). Right: ranked by measured energy per correct answer. ${h1?.statistic ?? ""}.`}
      legend={[
        { label: "Dense", swatch: "dense", mark: "line" },
        { label: "Mixture of experts", swatch: "moe", mark: "line" },
      ]}
      height={H}
      table={
        <DataTable
          dense
          rows={models}
          rowKey={(m) => m.id}
          initialSort={{ key: "cat", dir: "asc" }}
          columns={[
            { key: "m", header: "Model", render: (m) => m.label },
            { key: "cat", header: "Catalogue rank", numeric: true, sortValue: (m) => rankCat.get(m.id)!, render: (m) => rankCat.get(m.id) },
            { key: "ec", header: "Measured rank", numeric: true, sortValue: (m) => rankEc.get(m.id)!, render: (m) => rankEc.get(m.id) },
            { key: "s", header: "Score", numeric: true, render: (m) => sig(m.catalogue_score, 3) },
            { key: "e", header: "J / correct", numeric: true, render: (m) => joules(m.tasks.pooled.energy_per_correct_j) },
          ]}
        />
      }
      source={<SourceNote dataset="p2-model-task">Paper 2, hypothesis H1 (item-bootstrap CI)</SourceNote>}
    >
      <svg viewBox={`0 0 ${W} ${H}`} className="h-full w-full" role="img" aria-label="Slope chart of catalogue rank versus measured rank">
        <text x={xL} y={16} textAnchor="end" className="fill-ink-3 text-[11px] font-semibold uppercase tracking-wider">
          Catalogue score
        </text>
        <text x={xR} y={16} className="fill-ink-3 text-[11px] font-semibold uppercase tracking-wider">
          Measured J / correct
        </text>
        {models.map((m) => {
          const a = rankCat.get(m.id)!;
          const b = rankEc.get(m.id)!;
          const on = hover === null || hover === m.id;
          const cls = m.moe ? "stroke-moe" : "stroke-dense";
          return (
            <g key={m.id} onMouseEnter={() => setHover(m.id)} onMouseLeave={() => setHover(null)} opacity={on ? 1 : 0.18} className="cursor-default">
              <line x1={xL + 8} y1={y(a)} x2={xR - 8} y2={y(b)} className={cls} strokeWidth={hover === m.id ? 3 : 2} />
              <circle cx={xL + 8} cy={y(a)} r={4} className={m.moe ? "fill-moe" : "fill-dense"} />
              <circle cx={xR - 8} cy={y(b)} r={4} className={m.moe ? "fill-moe" : "fill-dense"} />
              <text x={xL - 4} y={y(a) + 4} textAnchor="end" className="fill-ink-2 text-[11.5px]">
                <tspan className="fill-ink-3 font-mono">{a}</tspan> {m.label}
              </text>
              <text x={xR + 4} y={y(b) + 4} className="fill-ink-2 text-[11.5px]">
                <tspan className="fill-ink-3 font-mono">{b}</tspan> {m.label}
              </text>
            </g>
          );
        })}
      </svg>
    </ChartFrame>
  );
}
