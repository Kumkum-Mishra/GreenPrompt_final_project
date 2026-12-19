"use client";

import { useMemo, useState } from "react";
import Badge from "@/components/ui/Badge";
import Callout from "@/components/ui/Callout";
import { Segmented, Select, Slider } from "@/components/ui/Controls";
import DataTable from "@/components/ui/DataTable";
import { Tex } from "@/components/ui/EquationClient";
import Panel from "@/components/ui/Panel";
import SourceNote from "@/components/ui/SourceNote";
import { cascadeEnergy, qStar } from "@/lib/energy";
import { joules, modelLabel, pct } from "@/lib/format";
import { getModel, models, registry } from "@/lib/registry";
import type { TaskId } from "@/types/research";

const TASKS: { value: TaskId; label: string }[] = [
  { value: "gsm8k", label: "Maths" },
  { value: "mmlu", label: "Knowledge" },
  { value: "squad", label: "Reading" },
  { value: "mbpp", label: "Code" },
];

export default function CascadeCalculator() {
  const [task, setTask] = useState<TaskId>("mmlu");
  const defaults = (t: TaskId) => registry.paper2.cascade.find((c) => c.task === t && c.variant.startsWith("exploratory"))!;
  const [s1, setS1] = useState(defaults("mmlu").s1);
  const [s2, setS2] = useState(defaults("mmlu").s2);
  const [large, setLarge] = useState(defaults("mmlu").large);
  const [q, setQ] = useState(0.3);

  const pickTask = (t: TaskId) => {
    const d = defaults(t);
    setTask(t);
    setS1(d.s1);
    setS2(d.s2);
    setLarge(d.large);
  };

  const e = useMemo(
    () => ({
      s1: getModel(s1).tasks[task].energy_per_request_j,
      s2: getModel(s2).tasks[task].energy_per_request_j,
      L: getModel(large).tasks[task].energy_per_request_j,
    }),
    [s1, s2, large, task]
  );
  const qs = qStar(e.s1, e.s2, e.L);
  const cascade = cascadeEnergy(e.s1, e.s2, e.L, q);
  const saves = cascade < e.L;
  const observed = registry.paper2.cascade.find(
    (c) => c.task === task && new Set([c.s1, c.s2]).has(s1) && new Set([c.s1, c.s2]).has(s2) && c.large === large
  );
  const opts = models.map((m) => ({ value: m.id, label: m.label }));

  return (
    <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
      <Panel title="Cascade break-even calculator" subtitle="Two cheap models answer every item; if they disagree, the large model is called.">
        <div className="space-y-5">
          <Segmented label="Task" value={task} onChange={pickTask} options={TASKS} />
          <div className="grid gap-4 sm:grid-cols-3">
            <Select label="Cheap model 1" value={s1} onChange={setS1} options={opts} />
            <Select label="Cheap model 2" value={s2} onChange={setS2} options={opts} />
            <Select label="Large model" value={large} onChange={setLarge} options={opts} />
          </div>
          <Slider label="Escalation rate q (share of items sent to the large model)" value={q} min={0} max={1} step={0.01} onChange={setQ} format={(v) => pct(v)} />

          <div>
            <div className="relative h-8 overflow-hidden rounded-md border border-line bg-bad/[0.06]">
              {qs > 0 && <div className="absolute inset-y-0 left-0 bg-good/15" style={{ width: `${Math.min(qs, 1) * 100}%` }} />}
              {qs > 0 && qs <= 1 && (
                <div className="absolute inset-y-0 w-0.5 bg-good" style={{ left: `${qs * 100}%` }}>
                  <span className="absolute -top-0.5 left-1.5 whitespace-nowrap text-2xs font-semibold text-good">q* = {pct(qs)}</span>
                </div>
              )}
              <div className="absolute inset-y-1 w-1 rounded bg-ink" style={{ left: `calc(${q * 100}% - 2px)` }} aria-hidden />
            </div>
            <div className="mt-1 flex justify-between text-2xs text-ink-3">
              <span>0% escalated</span>
              <span>{qs <= 0 ? "No escalation rate can make this cascade pay" : "green: cascade saves energy"}</span>
              <span>100%</span>
            </div>
          </div>
        </div>
      </Panel>

      <Panel title="Result" subtitle={<>Energy per item: <Tex>{"E_{s1} + E_{s2} + q\\,E_L"}</Tex> against <Tex>{"E_L"}</Tex></>}>
        <dl className="grid grid-cols-3 gap-4">
          {[
            ["Cheap 1", joules(e.s1)],
            ["Cheap 2", joules(e.s2)],
            ["Large", joules(e.L)],
          ].map(([k, v]) => (
            <div key={k}>
              <dt className="text-2xs uppercase tracking-wider text-ink-3">{k}</dt>
              <dd className="num font-mono text-base font-semibold text-ink">{v}</dd>
            </div>
          ))}
        </dl>
        <div className="mt-5 flex flex-wrap items-baseline gap-x-3 gap-y-1 border-t border-line pt-4">
          <span className="font-serif text-3xl font-semibold">{joules(cascade)}</span>
          <span className="text-sm text-ink-3">per item with the cascade at q = {pct(q)}</span>
          <Badge tone={saves ? "good" : "bad"}>{saves ? `saves ${pct(1 - cascade / e.L)}` : `costs ${pct(cascade / e.L - 1)} more`}</Badge>
        </div>
        <p className="mt-3 text-sm leading-6 text-ink-2">
          Break-even escalation rate <Tex>{`q^* = 1 - \\frac{E_{s1}+E_{s2}}{E_L} = ${qs.toFixed(2)}`}</Tex>.{" "}
          {qs <= 0 ? "The two cheap models together already cost more than the large one." : `The cascade pays only if fewer than ${pct(qs)} of items are escalated.`}
        </p>
        {observed ? (
          <Callout tone={observed.observed_saving ? "good" : "info"} className="mt-4" title="Measured in Paper 2">
            On the test half the escalation rate was {pct(observed.q_test)} against q* = {observed.q_star_cal.toFixed(2)} from the calibration half; the cascade{" "}
            {observed.observed_saving ? `saved ${observed.saving_pct_test.toFixed(1)}%` : `cost ${Math.abs(observed.saving_pct_test).toFixed(0)}% more`} with accuracy{" "}
            {pct(observed.acc_cascade_test)} vs {pct(observed.acc_large_test)}. The rule predicted the sign correctly.
          </Callout>
        ) : (
          <p className="mt-4 text-[0.8rem] text-ink-3">This combination was not run in Paper 2: measure q on a calibration sample before deploying.</p>
        )}
      </Panel>

      <div className="lg:col-span-2">
        <div className="panel p-2">
          <DataTable
            dense
            caption={<span className="px-3">All eight cascades run in Paper 2. The rule predicted the sign of the saving in every one.</span>}
            rows={registry.paper2.cascade}
            rowKey={(c) => `${c.task}-${c.variant}`}
            columns={[
              { key: "t", header: "Task", render: (c) => registry.tasks[c.task].benchmark },
              { key: "v", header: "Variant", render: (c) => (c.variant === "preregistered" ? "Preregistered" : "Two cheapest") },
              { key: "m", header: "Cheap models → large", render: (c) => `${modelLabel(c.s1)} + ${modelLabel(c.s2)} → ${modelLabel(c.large)}` },
              { key: "qs", header: "q*", numeric: true, render: (c) => c.q_star_cal.toFixed(2) },
              { key: "q", header: "q (test)", numeric: true, render: (c) => c.q_test.toFixed(2) },
              { key: "s", header: "Saving", numeric: true, render: (c) => `${c.saving_pct_test.toFixed(0)}%` },
              { key: "ok", header: "Sign", render: (c) => (c.sign_correct ? <Badge tone="good">predicted</Badge> : <Badge tone="bad">missed</Badge>) },
            ]}
          />
        </div>
        <SourceNote dataset="p2-policies" className="mt-2">
          Paper 2, hypothesis H5 and Equation 3
        </SourceNote>
      </div>
    </div>
  );
}
