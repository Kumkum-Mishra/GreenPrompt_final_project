import { AlertTriangle } from "lucide-react";
import Badge from "@/components/ui/Badge";
import Tooltip from "@/components/ui/Tooltip";
import { grams, int, joules, pct, share, sig, wattHours } from "@/lib/format";
import type { AnalyzeResponse } from "@/types/api";

export default function EstimatePanel({ r }: { r: AnalyzeResponse }) {
  const e = r.estimate!;
  const m = r.model!;
  const parts = [
    { key: "Input", value: e.input_j, cls: "bg-series-3" },
    { key: "Output", value: e.output_j, cls: "bg-dense" },
    { key: "Fixed + interaction", value: Math.max(e.fixed_j, 0) + Math.max(e.interaction_j, 0), cls: "bg-ink-3" },
  ];
  const sum = parts.reduce((a, p) => a + Math.max(p.value, 0), 0) || 1;
  return (
    <section className="panel overflow-hidden" aria-label="Energy estimate">
      <div className="grid gap-6 p-5 md:grid-cols-[1.3fr_1fr]">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <p className="eyebrow">Energy of this request</p>
            <Badge>{m.label}</Badge>
            {m.moe && <Badge tone="moe">MoE</Badge>}
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="font-serif text-[3.2rem] font-semibold leading-none text-ink">{int(e.total_j)}</span>
            <span className="text-lg font-medium text-ink-3">J</span>
            <Tooltip label="Range from the 95% confidence bounds of the four energy coefficients combined (conservative)." />
          </div>
          <p className="num mt-2 text-sm text-ink-3">
            range {int(e.low_j)}–{int(e.high_j)} J · {wattHours(e.total_j)} · {grams(e.grams_co2e)} at {int(e.grid_g_per_kwh)} g/kWh
          </p>
          {e.energy_per_correct_j && e.accuracy && (
            <p className="mt-3 text-sm text-ink-2">
              <span className="font-semibold text-ink">{joules(e.energy_per_correct_j)}</span> per correct answer at the measured accuracy of{" "}
              {pct(e.accuracy, 1)}.
            </p>
          )}
        </div>
        <dl className="grid grid-cols-2 content-start gap-x-4 gap-y-3 border-line md:border-l md:pl-6">
          <div>
            <dt className="text-2xs uppercase tracking-wider text-ink-3">Prompt</dt>
            <dd className="num font-mono text-base font-semibold text-ink">{int(r.prompt_tokens)} tok</dd>
          </div>
          <div>
            <dt className="text-2xs uppercase tracking-wider text-ink-3">Expected answer</dt>
            <dd className="num font-mono text-base font-semibold text-ink">{int(r.expected_output_tokens ?? 0)} tok</dd>
          </div>
          <div className="col-span-2">
            <dt className="text-2xs uppercase tracking-wider text-ink-3">Answer length from</dt>
            <dd className="text-[0.8rem] leading-5 text-ink-2">{r.expected_output_source}</dd>
          </div>
          <div className="col-span-2">
            <dt className="text-2xs uppercase tracking-wider text-ink-3">Cost per token</dt>
            <dd className="num text-[0.8rem] text-ink-2">
              input {sig(m.coefficients.c_p[0], 2)} J · output {sig(m.coefficients.c_d[0], 2)} J ({Math.round(m.coefficients.cd_over_cp)}×)
            </dd>
          </div>
        </dl>
      </div>
      <div className="border-t border-line px-5 py-4">
        <div className="flex h-3 w-full overflow-hidden rounded-full bg-surface-2" role="img" aria-label={`Output tokens are ${share(e.output_share ?? 0)} of the energy`}>
          {parts.map((p) => (
            <div key={p.key} className={p.cls} style={{ width: `${(Math.max(p.value, 0) / sum) * 100}%` }} />
          ))}
        </div>
        <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-ink-2">
          {parts.map((p) => (
            <li key={p.key} className="inline-flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-sm ${p.cls}`} aria-hidden />
              {p.key} <span className="num font-medium text-ink">{joules(Math.max(p.value, 0))}</span>
              <span className="text-ink-3">({share(Math.max(p.value, 0) / sum)})</span>
            </li>
          ))}
        </ul>
        {!e.in_calibrated_range && (
          <p className="mt-3 flex items-start gap-2 text-xs text-warn">
            <AlertTriangle aria-hidden className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            Outside the calibrated range (up to about 4,300 input and 16–512 output tokens, 1,024 tolerated): treat the estimate as an extrapolation.
          </p>
        )}
      </div>
    </section>
  );
}
