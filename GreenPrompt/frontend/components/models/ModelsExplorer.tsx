"use client";

import { useMemo, useState } from "react";
import { RotateCcw } from "lucide-react";
import ChartFrame from "@/components/charts/ChartFrame";
import ParetoChart from "@/components/charts/ParetoChart";
import Badge from "@/components/ui/Badge";
import DataTable, { type Column } from "@/components/ui/DataTable";
import { Segmented, Slider } from "@/components/ui/Controls";
import SourceNote from "@/components/ui/SourceNote";
import { joules, pct, sig, int, signedPct } from "@/lib/format";
import { benchmarkLabel, models, taskLabel } from "@/lib/registry";
import { pareto, smallestAdequate } from "@/lib/select";
import type { TaskKey } from "@/types/research";

const TASK_OPTIONS: { value: TaskKey; label: string }[] = [
  { value: "pooled", label: "All tasks" },
  { value: "gsm8k", label: "Maths" },
  { value: "mmlu", label: "Knowledge" },
  { value: "squad", label: "Reading" },
  { value: "mbpp", label: "Code" },
];

interface Row {
  id: string;
  label: string;
  family: string;
  moe: boolean;
  active: number;
  total: number;
  accuracy: number;
  ec: number;
  er: number;
  tout: number;
  cd: number;
  price: number;
  catalogue: number;
  adequate: boolean;
  front: boolean;
}

export default function ModelsExplorer() {
  const [task, setTask] = useState<TaskKey>("pooled");
  const best = useMemo(() => Math.max(...models.map((m) => m.tasks[task].accuracy)), [task]);
  const [gap, setGap] = useState(5); // pp below the best

  const threshold = best - gap / 100;
  const rows: Row[] = useMemo(() => {
    const base = models.map((m) => ({
      id: m.id,
      label: m.label,
      family: m.family,
      moe: m.moe,
      active: m.active_params_b,
      total: m.total_params_b,
      accuracy: m.tasks[task].accuracy,
      ec: m.tasks[task].energy_per_correct_j,
      er: m.tasks[task].energy_per_request_j,
      tout: m.tasks[task].output_tokens_mean,
      cd: m.coefficients.c_d[0],
      price: m.price_out_usd_per_m,
      catalogue: m.catalogue_score,
    }));
    const front = pareto(base);
    return base.map((r) => ({ ...r, adequate: r.accuracy >= threshold - 1e-9, front: front.has(r.id) }));
  }, [task, threshold]);

  const pick = smallestAdequate(rows, threshold);
  const catalogue = rows.reduce((a, b) => (b.catalogue > a.catalogue ? b : a));
  const mostAccurate = rows.reduce((a, b) => (b.accuracy > a.accuracy || (b.accuracy === a.accuracy && b.ec < a.ec) ? b : a));
  const cheapest = rows.reduce((a, b) => (b.ec < a.ec ? b : a));

  const columns: Column<Row>[] = [
    {
      key: "label",
      header: "Model",
      sortValue: (r) => r.label,
      render: (r) => (
        <span className="flex items-center gap-2">
          <span className={r.moe ? "font-medium text-ink" : "font-medium text-ink"}>{r.label}</span>
          {r.moe && <Badge tone="moe">MoE</Badge>}
          {r.id === pick.id && <Badge tone="accent">Pick</Badge>}
        </span>
      ),
    },
    {
      key: "params",
      header: "Params",
      numeric: true,
      sortValue: (r) => r.active,
      render: (r) => (r.moe ? `${sig(r.active, 2)} / ${int(r.total)} B` : `${sig(r.total, 2)} B`),
    },
    { key: "acc", header: "Accuracy", numeric: true, sortValue: (r) => r.accuracy, render: (r) => <span className={r.adequate ? "text-ink" : "text-ink-3"}>{pct(r.accuracy, 1)}</span> },
    { key: "er", header: "J / request", numeric: true, sortValue: (r) => r.er, render: (r) => joules(r.er) },
    { key: "ec", header: "J / correct", numeric: true, sortValue: (r) => r.ec, render: (r) => <span className="font-semibold text-ink">{joules(r.ec)}</span> },
    { key: "tout", header: "Answer tok", numeric: true, sortValue: (r) => r.tout, render: (r) => int(r.tout) },
    { key: "cd", header: "J / out tok", numeric: true, sortValue: (r) => r.cd, render: (r) => sig(r.cd, 2), title: "c_d: energy per output token" },
    { key: "price", header: "$ / M out", numeric: true, sortValue: (r) => r.price, render: (r) => `$${sig(r.price, 2)}`, title: "Listed output price, OpenRouter snapshot 18 Dec 2026" },
    { key: "cat", header: "Catalogue", numeric: true, sortValue: (r) => r.catalogue, render: (r) => sig(r.catalogue, 3) },
  ];

  return (
    <div className="space-y-6">
      <div className="panel flex flex-wrap items-end gap-x-8 gap-y-4 px-5 py-4">
        <div className="space-y-1.5">
          <p className="text-[0.8rem] font-medium text-ink-2">Task</p>
          <Segmented label="Task" value={task} onChange={setTask} options={TASK_OPTIONS} />
        </div>
        <Slider
          className="min-w-[16rem] flex-1"
          label={`Accuracy bar: within ${gap} pp of the best (${pct(best, 1)})`}
          value={gap}
          min={0}
          max={20}
          onChange={setGap}
          format={() => `≥ ${pct(threshold, 1)}`}
          hint="Paper 2's rule uses 5 pp. Raise the bar to trade energy for accuracy."
        />
        <button
          type="button"
          onClick={() => {
            setTask("pooled");
            setGap(5);
          }}
          className="inline-flex h-8 items-center gap-1.5 rounded-md px-2 text-xs font-medium text-ink-3 hover:bg-surface-2 hover:text-ink"
        >
          <RotateCcw aria-hidden className="h-3.5 w-3.5" /> Reset
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <ChartFrame
          title={`Accuracy against energy per correct answer · ${taskLabel(task)}`}
          subtitle={`${benchmarkLabel(task)}${task === "pooled" ? " (800 items)" : " (200 items)"}. The pick is circled; faded models miss the accuracy bar.`}
          legend={[
            { label: "Dense", swatch: "dense", mark: "circle" },
            { label: "Mixture of experts", swatch: "moe", mark: "triangle" },
            { label: "Efficient front", swatch: "ink-3", mark: "dash" },
          ]}
          height={400}
          table={
            <DataTable
              dense
              rows={rows}
              rowKey={(r) => r.id}
              initialSort={{ key: "ec", dir: "asc" }}
              columns={columns.filter((c) => ["label", "acc", "ec"].includes(c.key))}
            />
          }
          source={<SourceNote dataset="p2-model-task">Paper 2, measured on an A100; accuracy graded by one script for all models</SourceNote>}
        >
          <ParetoChart
            points={rows.map((r) => ({
              id: r.id,
              label: r.label,
              moe: r.moe,
              accuracy: r.accuracy,
              ec: r.ec,
              pareto: r.front,
              recommended: r.id === pick.id,
              dimmed: !r.adequate,
              extra: [
                ["J per request", joules(r.er)],
                ["Answer length", `${int(r.tout)} tokens`],
              ],
            }))}
          />
        </ChartFrame>

        <aside className="panel flex flex-col p-5" aria-live="polite">
          <p className="eyebrow">Recommended</p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <h3 className="font-serif text-2xl font-semibold">{pick.label}</h3>
            {pick.moe && <Badge tone="moe">MoE · {sig(pick.active, 2)} B active</Badge>}
          </div>
          <p className="mt-2 text-[0.8rem] leading-5 text-ink-3">
            Lowest energy per correct answer among models with accuracy ≥ {pct(threshold, 1)}.
          </p>
          <dl className="mt-5 grid grid-cols-2 gap-x-4 gap-y-4">
            {[
              ["Accuracy", pct(pick.accuracy, 1)],
              ["J per correct", joules(pick.ec)],
              ["J per request", joules(pick.er)],
              ["Answer length", `${int(pick.tout)} tok`],
            ].map(([k, v]) => (
              <div key={k}>
                <dt className="text-2xs uppercase tracking-wider text-ink-3">{k}</dt>
                <dd className="num mt-0.5 font-mono text-[1.05rem] font-semibold text-ink">{v}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-6 space-y-3 border-t border-line pt-4 text-[0.8rem] leading-5">
            <Compare label="Catalogue score would pick" row={catalogue} pick={pick} />
            <Compare label="Most accurate" row={mostAccurate} pick={pick} />
            <Compare label="Cheapest overall" row={cheapest} pick={pick} />
          </div>
        </aside>
      </div>

      <div className="panel p-2">
        <DataTable
          rows={rows}
          rowKey={(r) => r.id}
          initialSort={{ key: "ec", dir: "asc" }}
          highlight={(r) => r.id === pick.id}
          caption={
            <span className="px-3">
              All 14 models on {taskLabel(task).toLowerCase()}. Grey accuracy: below the bar. Sort by any column.
            </span>
          }
          columns={columns}
        />
      </div>
    </div>
  );
}

function Compare({ label, row, pick }: { label: string; row: Row; pick: Row }) {
  const same = row.id === pick.id;
  return (
    <div className="flex items-start justify-between gap-3">
      <div>
        <p className="text-ink-3">{label}</p>
        <p className="font-medium text-ink">{row.label}</p>
      </div>
      <p className="num text-right text-ink-2">
        {same ? (
          <span className="text-ink-3">same model</span>
        ) : (
          <>
            {signedPct((row.ec / pick.ec - 1) * 100)} energy
            <br />
            {(row.accuracy - pick.accuracy) * 100 >= 0 ? "+" : "−"}
            {Math.abs((row.accuracy - pick.accuracy) * 100).toFixed(1)} pp acc.
          </>
        )}
      </p>
    </div>
  );
}
