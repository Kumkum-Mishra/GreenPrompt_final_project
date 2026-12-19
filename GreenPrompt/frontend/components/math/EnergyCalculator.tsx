"use client";

import { useState } from "react";
import { Select, Slider } from "@/components/ui/Controls";
import { TexBlock } from "@/components/ui/EquationClient";
import { requestEnergy } from "@/lib/energy";
import { int, joules, pct, sig, wattHours } from "@/lib/format";
import { getModel, models } from "@/lib/registry";

/** 3.3e-5 -> 3.3 \times 10^{-5} for KaTeX */
function sci(x: number): string {
  const [m, e] = x.toExponential(1).split("e");
  return `${m}{\\times}10^{${Number(e)}}`;
}

export default function EnergyCalculator() {
  const [id, setId] = useState("qwen3:30b-a3b-instruct-2507-q4_K_M");
  const [tin, setTin] = useState(300);
  const [tout, setTout] = useState(200);
  const m = getModel(id);
  const c = m.coefficients;
  const e = requestEnergy(c, tin, tout);
  const parts = [
    { k: "Fixed e₀", v: Math.max(e.fixed, 0), cls: "bg-ink-3" },
    { k: "Input c_p·T_in", v: e.input, cls: "bg-series-3" },
    { k: "Output c_d·T_out", v: e.output, cls: "bg-dense" },
    { k: "Interaction", v: Math.max(e.interaction, 0), cls: "bg-series-4" },
  ];
  const sum = parts.reduce((a, p) => a + p.v, 0) || 1;
  return (
    <div className="panel grid gap-6 p-5 md:grid-cols-[1fr_1.1fr]">
      <div className="space-y-5">
        <Select label="Model" value={id} onChange={setId} options={models.map((x) => ({ value: x.id, label: x.label }))} />
        <Slider label="Input tokens T_in" value={tin} min={0} max={4300} step={10} onChange={setTin} format={(v) => int(v)} />
        <Slider label="Output tokens T_out" value={tout} min={0} max={1024} step={4} onChange={setTout} format={(v) => int(v)} />
        <p className="text-2xs leading-4 text-ink-3">
          Calibrated on 18 blocks per model: about 105–4,300 input and 16–512 output tokens (R² = {sig(c.r2, 3)}).
        </p>
      </div>
      <div className="min-w-0">
        <div className="overflow-x-auto rounded-md bg-surface-2 px-3 py-2 text-[0.9rem]">
          <TexBlock>{`\\begin{aligned} E &= ${sig(c.e0[0], 3)} + ${sig(c.c_p[0], 3)}\\cdot ${tin} \\\\ &\\quad + ${sig(c.c_d[0], 3)}\\cdot ${tout} + ${sci(c.c_x[0])}\\cdot ${tin}\\cdot ${tout} \\end{aligned}`}</TexBlock>
        </div>
        <div className="mt-4 flex items-baseline gap-2">
          <span className="font-serif text-4xl font-semibold">{joules(e.total)}</span>
          <span className="text-sm text-ink-3">
            {wattHours(e.total)} · range {int(e.low)}–{int(e.high)} J
          </span>
        </div>
        <div className="mt-4 flex h-3 overflow-hidden rounded-full bg-surface-2" aria-hidden>
          {parts.map((p) => (
            <div key={p.k} className={p.cls} style={{ width: `${(p.v / sum) * 100}%` }} />
          ))}
        </div>
        <ul className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-ink-2">
          {parts.map((p) => (
            <li key={p.k} className="flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-sm ${p.cls}`} aria-hidden />
              {p.k} <span className="num ml-auto font-medium text-ink">{joules(p.v)}</span>
              <span className="num w-9 text-right text-ink-3">{pct(p.v / sum)}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-[0.8rem] leading-5 text-ink-3">
          At these lengths the answer takes {pct(e.output / Math.max(e.output + e.input, 1e-9))} of the token energy: one output token costs{" "}
          {Math.round(c.cd_over_cp)}× one input token on this model.
        </p>
      </div>
    </div>
  );
}
