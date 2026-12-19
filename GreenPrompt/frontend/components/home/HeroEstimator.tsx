"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight } from "lucide-react";
import { Select } from "@/components/ui/Controls";
import { requestEnergy, roughTokens } from "@/lib/energy";
import { int, joules, share, wattHours } from "@/lib/format";
import { getModel, models } from "@/lib/registry";

const SAMPLE = "Explain why the sky is blue to a ten-year-old.";

/** Client-side estimate (no server needed): rough token count and the model's pooled answer length. */
export default function HeroEstimator() {
  const [text, setText] = useState(SAMPLE);
  const [id, setId] = useState("qwen3:30b-a3b-instruct-2507-q4_K_M");
  const m = getModel(id);
  const tIn = roughTokens(text);
  const tOut = m.tasks.pooled.output_tokens_mean;
  const e = useMemo(() => requestEnergy(m.coefficients, tIn, tOut), [m, tIn, tOut]);
  const short = requestEnergy(m.coefficients, tIn, tOut * 0.5).total;
  return (
    <div className="panel p-5 shadow-pop">
      <div className="flex items-center justify-between">
        <p className="text-sm font-semibold text-ink">Try it</p>
        <span className="text-2xs uppercase tracking-wider text-ink-3">no account, nothing stored</span>
      </div>
      <label htmlFor="hero-prompt" className="sr-only">
        Prompt
      </label>
      <textarea
        id="hero-prompt"
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={3}
        className="mt-3 w-full resize-none rounded-md border border-line-strong bg-bg px-3 py-2.5 font-mono text-[0.82rem] leading-6 text-ink focus:border-accent focus:outline-none"
      />
      <div className="mt-3 grid grid-cols-[1fr_auto] items-end gap-3">
        <Select label="Model" value={id} onChange={setId} options={models.map((x) => ({ value: x.id, label: x.label }))} />
        <Link
          href={`/optimizer?p=${encodeURIComponent(text)}&m=${encodeURIComponent(id)}`}
          className="inline-flex h-9 items-center gap-1.5 rounded-md bg-accent px-3 text-sm font-medium text-on-accent hover:bg-accent-strong"
        >
          Full analysis <ArrowRight aria-hidden className="h-3.5 w-3.5" />
        </Link>
      </div>
      <div className="mt-5 grid grid-cols-3 gap-3 border-t border-line pt-4" aria-live="polite">
        <div>
          <p className="text-2xs uppercase tracking-wider text-ink-3">Estimate</p>
          <p className="num font-serif text-2xl font-semibold text-ink">{joules(e.total)}</p>
          <p className="num text-2xs text-ink-3">{wattHours(e.total)}</p>
        </div>
        <div>
          <p className="text-2xs uppercase tracking-wider text-ink-3">From the answer</p>
          <p className="num font-serif text-2xl font-semibold text-ink">{share(e.output / Math.max(e.output + e.input, 1e-9))}</p>
          <p className="num text-2xs text-ink-3">≈ {int(tOut)} answer tokens</p>
        </div>
        <div>
          <p className="text-2xs uppercase tracking-wider text-ink-3">Half-length answer</p>
          <p className="num font-serif text-2xl font-semibold text-good">−{joules(e.total - short)}</p>
          <p className="num text-2xs text-ink-3">vs ≈ {int(tIn)} prompt tokens</p>
        </div>
      </div>
    </div>
  );
}
