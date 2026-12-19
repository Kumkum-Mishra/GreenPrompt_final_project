import Link from "next/link";
import { ArrowRight, Gauge, ListOrdered, ScanSearch, Scale } from "lucide-react";
import HomePareto from "@/components/home/HomePareto";
import HeroEstimator from "@/components/home/HeroEstimator";
import { ButtonLink } from "@/components/ui/Button";
import Section from "@/components/ui/Section";
import StatTile from "@/components/ui/StatTile";
import { pct } from "@/lib/format";
import { headline, registry } from "@/lib/registry";

export default function HomePage() {
  const h = headline();
  const oc = registry.paper1.output_control.A;
  return (
    <>
      {/* ------------------------------------------------------------ hero */}
      <section className="border-b border-line">
        <div className="container grid items-center gap-12 py-16 md:py-20 lg:grid-cols-[1.1fr_1fr]">
          <div>
            <p className="eyebrow">Measured, not modelled from catalogues</p>
            <h1 className="mt-4 text-[2.6rem] font-semibold leading-[1.05] md:text-[3.4rem]">
              Know the energy of a prompt <span className="text-accent">before</span> you send it.
            </h1>
            <p className="mt-5 max-w-xl text-[1.08rem] leading-8 text-ink-2">
              GreenPrompt estimates the GPU energy of a language-model request from measurements of {h.nModels} open models, tells you which change
              actually saves energy, and picks the model with the lowest energy per correct answer.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink href="/optimizer" size="lg">
                Open the optimizer <ArrowRight aria-hidden className="h-4 w-4" />
              </ButtonLink>
              <ButtonLink href="/mathematics" size="lg" variant="secondary">
                See the method
              </ButtonLink>
            </div>
            <p className="mt-6 text-xs text-ink-3">{registry.meta.hardware}. GPU board energy only.</p>
          </div>
          <HeroEstimator />
        </div>
      </section>

      {/* ------------------------------------------------------- headlines */}
      <section className="border-b border-line bg-surface/50">
        <div className="container grid gap-8 py-12 sm:grid-cols-2 lg:grid-cols-4">
          <StatTile
            value={`${Math.round(h.ratioMin)}–${Math.round(h.ratioMax)}`}
            unit="×"
            label="An output token costs this much more than an input token"
            source="Paper 2 · coefficients"
            href="/mathematics#output"
          />
          <StatTile value={h.spread.toFixed(1)} unit="×" label="Spread in energy per correct answer across 14 models" source="Paper 2 · 800 items" href="/models" />
          <StatTile value={h.catalogueTau.toFixed(2)} label="Agreement (τ) between a catalogue score and measured energy" source="Paper 2 · H1" href="/models#catalogue" />
          <StatTile
            value={`${Math.round(oc.energy_saving_pct[0])}–${Math.round(oc.energy_saving_pct[1])}`}
            unit="%"
            label="Energy saved by asking for a shorter answer (SQuAD)"
            source="Paper 1 · E4"
            href="/mathematics#control"
          />
        </div>
      </section>

      <div className="container">
        {/* ------------------------------------------------------ findings */}
        <Section eyebrow="What the measurements showed" title="Three findings the platform is built on">
          <div className="grid gap-px overflow-hidden rounded-lg border border-line bg-line md:grid-cols-3">
            {[
              {
                n: "01",
                t: "The answer, not the prompt, sets the energy",
                d: `Prefill reads the prompt in one parallel pass; decoding writes the answer token by token. Trimming a short prompt saves almost nothing; a shorter answer saved ${Math.round(oc.energy_saving_pct[0])}–${Math.round(oc.energy_saving_pct[1])}% on SQuAD.`,
                href: "/mathematics#output",
              },
              {
                n: "02",
                t: "Rewriting prompts with a model does not pay",
                d: "The neural rewriter of the first prototype cost more energy to run than it saved, at every prompt length. Compression pays only above a break-even length, and often costs accuracy.",
                href: "/mathematics#compression",
              },
              {
                n: "03",
                t: "Catalogues do not find efficient models",
                d: `Price and context barely tracked measured energy (τ = ${h.catalogueTau.toFixed(2)}). The two mixture-of-experts models were among both the most accurate and the cheapest per correct answer.`,
                href: "/models#catalogue",
              },
            ].map((f) => (
              <Link key={f.n} href={f.href} className="group bg-surface p-6 transition-colors hover:bg-surface-2/60">
                <span className="font-mono text-xs text-accent">{f.n}</span>
                <h3 className="mt-3 font-serif text-xl font-semibold leading-snug">{f.t}</h3>
                <p className="mt-3 text-[0.9rem] leading-7 text-ink-2">{f.d}</p>
                <span className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-accent">
                  Evidence <ArrowRight aria-hidden className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                </span>
              </Link>
            ))}
          </div>
        </Section>

        {/* ---------------------------------------------------- how it works */}
        <Section eyebrow="How it works" title="From a prompt to a decision in four steps" className="border-t border-line">
          <ol className="grid gap-8 md:grid-cols-4">
            {[
              { i: ScanSearch, t: "Detect the task", d: "Maths, knowledge, reading and code map to a measured benchmark; open writing and images are flagged as not measured." },
              { i: Gauge, t: "Estimate the energy", d: "Each model's measured cost per input and output token, and its measured answer length for that task." },
              { i: ListOrdered, t: "Rank the levers", d: "Shorter answers first, compression only past its break-even length, neural rewriting never. A meaning guard protects numbers and code." },
              { i: Scale, t: "Choose the model", d: "The cheapest model per correct answer that stays within 5 pp of the most accurate one." },
            ].map((s, k) => (
              <li key={s.t} className="relative">
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-md border border-line bg-surface text-accent">
                    <s.i aria-hidden className="h-4 w-4" />
                  </span>
                  <span className="font-mono text-xs text-ink-3">Step {k + 1}</span>
                </div>
                <h3 className="mt-4 font-sans text-base font-semibold text-ink">{s.t}</h3>
                <p className="mt-1.5 text-[0.88rem] leading-6 text-ink-2">{s.d}</p>
              </li>
            ))}
          </ol>
        </Section>

        {/* ------------------------------------------------------ featured */}
        <Section
          eyebrow="Featured figure"
          title="Accuracy against energy per correct answer"
          lede={`Fourteen models, ${h.items} items. The dashed line is the efficient front: no model is both more accurate and cheaper than a model on it.`}
          className="border-t border-line"
          actions={
            <ButtonLink href="/models" variant="secondary" size="sm">
              Explore models <ArrowRight aria-hidden className="h-3.5 w-3.5" />
            </ButtonLink>
          }
        >
          <HomePareto />
        </Section>

        {/* -------------------------------------------------------- papers */}
        <Section eyebrow="Research" title="Built on two measurement studies" className="border-t border-line">
          <div className="grid gap-5 md:grid-cols-2">
            {[registry.meta.sources.paper1, registry.meta.sources.paper2].map((p, i) => (
              <Link key={p.title} href="/research" className="panel group block p-6 transition-colors hover:border-line-strong">
                <p className="eyebrow">
                  Paper {i + 1} · {p.status}
                </p>
                <h3 className="mt-3 font-serif text-lg font-semibold leading-snug">{p.title}</h3>
                <p className="mt-3 text-[0.8rem] text-ink-3">{p.authors}</p>
              </Link>
            ))}
          </div>
          <p className="mt-6 text-[0.85rem] text-ink-3">
            Oracle routing headroom in Paper 2: {pct(h.oracleSaving)} energy with {h.oracleAccGain.toFixed(0)} pp higher accuracy, a target no realistic policy has
            reached yet.
          </p>
        </Section>
      </div>
    </>
  );
}
