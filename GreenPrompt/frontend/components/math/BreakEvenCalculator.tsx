"use client";

import { useMemo, useState } from "react";
import { CartesianGrid, ComposedChart, ErrorBar, Line, ReferenceLine, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from "recharts";
import ChartFrame from "@/components/charts/ChartFrame";
import { TooltipCard } from "@/components/charts/ChartTooltip";
import Badge from "@/components/ui/Badge";
import { Select, Slider } from "@/components/ui/Controls";
import { TexBlock } from "@/components/ui/EquationClient";
import SourceNote from "@/components/ui/SourceNote";
import { breakEven, netCompressionSaving } from "@/lib/energy";
import { int, joules, pct, sig } from "@/lib/format";
import { models, registry } from "@/lib/registry";

type Opt = { value: string; label: string; group: string; cP: number; cD: number };

export default function BreakEvenCalculator() {
  const opts: Opt[] = useMemo(
    () => [
      ...registry.paper1.reference_models.map((m) => ({ value: `p1:${m.id}`, label: m.label, group: "Paper 1 (with measured savings)", cP: m.c_p[0], cD: m.c_d[0] })),
      ...models.map((m) => ({ value: m.id, label: m.label, group: "Paper 2 models", cP: m.coefficients.c_p[0], cD: m.coefficients.c_d[0] })),
    ],
    []
  );
  const [modelKey, setModelKey] = useState(opts[1].value);
  const [compId, setCompId] = useState("llmlingua2");
  const comp = registry.paper1.compressors.find((c) => c.id === compId)!;
  const [r, setR] = useState(comp.ratio_removed);
  const [dOut, setDOut] = useState(5);
  const m = opts.find((o) => o.value === modelKey)!;
  const a = comp.a_j[0];
  const b = comp.b_j_per_token[0];
  const L0 = breakEven(a, b, m.cP, r);
  const L1 = breakEven(a, b, m.cP, r, m.cD, dOut);
  const Lmax = Math.min(Math.max(Number.isFinite(L1) ? L1 * 2.2 : 0, 2500), 12000);
  const curve = Array.from({ length: 41 }, (_, i) => {
    const L = (Lmax * i) / 40;
    return { L, base: netCompressionSaving(L, a, b, m.cP, r), rebound: netCompressionSaving(L, a, b, m.cP, r, m.cD, dOut) };
  });
  const p1Model = modelKey.startsWith("p1:") ? (modelKey.includes("mistral") ? "mistral:7b" : "llama3.2:3b") : null;
  const measured =
    p1Model && compId === "llmlingua2"
      ? registry.paper1.e4_cells
          .filter((c) => c.model === p1Model && c.workload === "A" && c.condition === "I3")
          .map((c) => ({ L: c.level, S: c.S_mean, err: [c.S_mean - c.S_lo, c.S_hi - c.S_mean] as [number, number], dOut: c.dT_out, acc: c.d_acc }))
      : [];

  return (
    <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
      <div className="panel space-y-5 p-5">
        <Select label="Target model" value={modelKey} onChange={setModelKey} options={opts} />
        <Select
          label="Compressor"
          value={compId}
          onChange={(v) => {
            setCompId(v);
            setR(registry.paper1.compressors.find((c) => c.id === v)!.ratio_removed);
          }}
          options={registry.paper1.compressors.map((c) => ({ value: c.id, label: c.label }))}
        />
        <Slider label="Share of tokens removed r" value={r} min={0.02} max={0.9} step={0.01} onChange={setR} format={(v) => pct(v)} hint={`Measured: ${pct(comp.ratio_removed)} for this compressor`} />
        <Slider label="Longer answers after compression ΔT_out" value={dOut} min={0} max={30} step={0.5} onChange={setDOut} format={(v) => `+${v} tok`} hint="Paper 1 measured +1 to +8 tokens on SQuAD and up to +27 on GSM8K" />
        <div className="space-y-2 border-t border-line pt-4">
          <p className="text-2xs uppercase tracking-wider text-ink-3">Break-even length L*</p>
          {Number.isFinite(L1) ? (
            <p className="font-serif text-3xl font-semibold">{int(L1)} tokens</p>
          ) : (
            <p className="font-serif text-2xl font-semibold text-bad">never pays</p>
          )}
          <p className="text-[0.8rem] leading-5 text-ink-3">
            {Number.isFinite(L0) ? `${int(L0)} tokens if answers did not get longer.` : `The compressor costs ${sig(b, 2)} J per token but saves only ${sig(m.cP * r, 2)} J per token on this model.`}
          </p>
          <Badge tone="neutral">
            a = {sig(a, 3)} J · b = {sig(b, 2)} J/token · c_p = {sig(m.cP, 2)} J/token
          </Badge>
        </div>
      </div>
      <ChartFrame
        title="Net saving against compressible prompt length"
        subtitle={
          measured.length
            ? "Lines: prediction from the calibration (E1). Points: savings measured afterwards on SQuAD (E4) with 95% CIs."
            : "Lines: prediction from the compressor and model coefficients. Choose a Paper 1 model to overlay measured savings."
        }
        legend={[
          { label: "Prompt-side saving only", swatch: "ink-3", mark: "dash" },
          { label: "Including longer answers", swatch: "dense", mark: "line" },
          ...(measured.length ? [{ label: "Measured (E4)", swatch: "moe" as const, mark: "circle" as const }] : []),
        ]}
        height={380}
        source={<SourceNote dataset="p1-e4">Paper 1, experiments E1 (compressor cost) and E4 (break-even, rebound)</SourceNote>}
      >
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={curve} margin={{ top: 12, right: 24, bottom: 26, left: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis type="number" dataKey="L" domain={[0, Lmax]} tickFormatter={(v) => int(v)} tickLine={false} label={{ value: "Compressible tokens in the prompt", position: "insideBottom", offset: -14 }} />
            <YAxis width={56} tickLine={false} axisLine={false} tickFormatter={(v) => `${v} J`} />
            <ReferenceLine y={0} stroke="rgb(var(--axis))" strokeWidth={1.5} />
            {Number.isFinite(L1) && L1 <= Lmax && (
              <ReferenceLine x={L1} stroke="rgb(var(--accent))" strokeDasharray="3 3" label={{ value: `L* ≈ ${int(L1)}`, position: "insideTopRight", fill: "rgb(var(--accent))", fontSize: 11 }} />
            )}
            <Line dataKey="base" stroke="rgb(var(--ink-3))" strokeDasharray="4 3" strokeWidth={1.5} dot={false} isAnimationActive={false} />
            <Line dataKey="rebound" stroke="rgb(var(--series-1))" strokeWidth={2} dot={false} isAnimationActive={false} />
            {measured.length > 0 && (
              <Scatter data={measured} dataKey="S" fill="rgb(var(--series-2))" isAnimationActive={false}>
                <ErrorBar dataKey="err" direction="y" width={4} stroke="rgb(var(--series-2))" />
              </Scatter>
            )}
            <Tooltip
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const p = payload[0].payload as { L: number; base?: number; rebound?: number; S?: number; dOut?: number; acc?: number };
                if (p.S !== undefined)
                  return <TooltipCard title={`Measured at ${p.L} tokens`} rows={[["Net saving", joules(p.S)], ["Longer answers", `+${p.dOut?.toFixed(1)} tok`], ["Accuracy", `${((p.acc ?? 0) * 100).toFixed(0)} pp`]]} />;
                return <TooltipCard title={`${int(p.L)} compressible tokens`} rows={[["Prompt-side only", joules(p.base ?? 0)], ["With longer answers", joules(p.rebound ?? 0)]]} />;
              }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </ChartFrame>
      <div className="lg:col-span-2 overflow-x-auto rounded-md bg-surface-2 px-4 py-2 text-sm">
        <TexBlock>{`L^* = \\frac{a + c_d\\,\\Delta T_{out}}{c_p\\,r - b} = \\frac{${sig(a, 3)} + ${sig(m.cD, 3)}\\cdot ${dOut}}{${sig(m.cP, 3)}\\cdot ${r.toFixed(2)} - ${sig(b, 3)}} ${Number.isFinite(L1) ? `\\approx ${int(L1)}` : "\\to \\infty"}`}</TexBlock>
      </div>
    </div>
  );
}
