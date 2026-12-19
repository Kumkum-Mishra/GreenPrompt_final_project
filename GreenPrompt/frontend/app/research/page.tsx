import type { Metadata } from "next";
import FigureGallery from "@/components/research/FigureGallery";
import Badge from "@/components/ui/Badge";
import Callout from "@/components/ui/Callout";
import Section, { PageHeader } from "@/components/ui/Section";
import SourceNote from "@/components/ui/SourceNote";
import { int, pct, pp } from "@/lib/format";
import { headline, registry } from "@/lib/registry";

export const metadata: Metadata = {
  title: "Research",
  description: "The two studies behind the platform, their hypotheses, results, figures and how to cite them.",
};

function PaperHeader({ n, p }: { n: number; p: { title: string; authors: string; status: string } }) {
  return (
    <div className="max-w-3xl">
      <div className="flex flex-wrap items-center gap-2">
        <p className="eyebrow">Paper {n}</p>
        <Badge tone={p.status.startsWith("Under") ? "warn" : "neutral"}>{p.status}</Badge>
      </div>
      <h2 className="mt-3 text-[1.7rem] font-semibold leading-tight">{p.title}</h2>
      <p className="mt-2 text-sm text-ink-3">{p.authors}</p>
    </div>
  );
}

export default function ResearchPage() {
  const { meta, paper1, paper2, figures } = registry;
  const h = headline();
  const ref = paper1.reference_models;
  const cells = paper1.e4_cells;
  const summarise = (cond: string) => {
    const c = cells.filter((x) => x.condition === cond);
    const s = c.map((x) => x.S_pct_of_E0);
    const a = c.map((x) => x.d_acc * 100);
    return { sLo: Math.min(...s), sHi: Math.max(...s), aLo: Math.min(...a), aHi: Math.max(...a) };
  };
  const conds = ["I1", "I2", "I3", "I4", "I5"];
  const verdict: Record<string, [string, "good" | "warn" | "bad" | "neutral"]> = {
    I1: ["safe, saves little", "neutral"],
    I2: ["never pays", "bad"],
    I3: ["pays only on long prompts; costs accuracy", "warn"],
    I4: ["main lever", "good"],
    I5: ["harmful", "bad"],
  };
  const pred = paper1.e4_prediction;

  return (
    <>
      <PageHeader
        eyebrow="Research"
        title="Two studies, one question: what actually saves inference energy?"
        lede="The platform is the working version of two measurement studies. Both were preregistered, run on validated GPU energy counters and packaged with their data and analysis code."
      />
      <div className="container">
        <Section>
          <PaperHeader n={1} p={meta.sources.paper1} />
          <div className="mt-8 grid gap-8 lg:grid-cols-[1.2fr_1fr]">
            <div className="prose-body max-w-none">
              <p>
                The first study asked when shortening a prompt saves energy. It calibrated an energy model on two locally served models (an output token cost{" "}
                {Math.round(ref[0].cd_over_cp)}× and {Math.round(ref[1].cd_over_cp)}× an input token), tested what predicts energy, retrained the
                platform&apos;s FLAN-T5 rewriter with a fact guard, and then measured every intervention on SQuAD and GSM8K at increasing prompt lengths.
              </p>
              <p>
                <strong>Output control was the only reliable lever.</strong> Neural rewriting never paid for itself, LLMLingua-2 compression paid only above
                a break-even length that the energy model predicted, and longer answers after compression (the rebound term) pushed that break-even further
                out. The energy model predicted the sign of the saving for {pct(pred[0].sign_agree)} and {pct(pred[1].sign_agree)} of held-out items.
              </p>
            </div>
            <div className="panel p-2">
              <table className="w-full text-sm">
                <caption className="px-3 pb-2 pt-2 text-left text-[0.8rem] text-ink-3">Interventions in experiment E4: range over models and prompt lengths</caption>
                <thead>
                  <tr className="border-b border-line-strong text-2xs uppercase tracking-wider text-ink-3">
                    <th className="px-3 py-2 text-left font-semibold">Intervention</th>
                    <th className="px-3 py-2 text-right font-semibold">Net saving</th>
                    <th className="px-3 py-2 text-right font-semibold">Accuracy</th>
                  </tr>
                </thead>
                <tbody>
                  {conds.map((c) => {
                    const s = summarise(c);
                    return (
                      <tr key={c} className="border-b border-line/70 align-top">
                        <td className="px-3 py-2">
                          <p className="font-medium text-ink">{paper1.interventions[c]}</p>
                          <Badge tone={verdict[c][1]} className="mt-1 whitespace-normal">
                            {verdict[c][0]}
                          </Badge>
                        </td>
                        <td className="num px-3 py-2 text-right text-ink-2">
                          {s.sLo.toFixed(0)} to {s.sHi.toFixed(0)}%
                        </td>
                        <td className="num px-3 py-2 text-right text-ink-2">
                          {pp(s.aLo)} to {pp(s.aHi)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <SourceNote dataset="p1-e4" className="px-3 py-2">
                Paper 1, experiment E4
              </SourceNote>
            </div>
          </div>
          <div className="mt-10">
            <FigureGallery figures={figures.filter((f) => f.paper === "paper1")} />
          </div>
        </Section>

        <Section className="border-t border-line">
          <PaperHeader n={2} p={meta.sources.paper2} />
          <div className="mt-8 grid gap-8 lg:grid-cols-[1fr_1.2fr]">
            <div className="prose-body max-w-none">
              <p>
                The second study asked whether the attributes that catalogues list (price, context length, model size) and the multi-criteria scores built
                from them identify energy-efficient models. Fourteen open models answered the same {int(h.items)} items; energy per correct answer varied{" "}
                {h.spread.toFixed(1)}× while accuracy ranged from {pct(h.accMin)} to {pct(h.accMax)}.
              </p>
              <p>
                <strong>Catalogue scores did not find the efficient models; measured inputs did.</strong> Per-token energy followed active parameters, so the
                two mixture-of-experts models were among both the most accurate and the cheapest. A closed-form break-even rule predicted every cascade
                outcome, but against an efficient baseline realistic routing either lost accuracy or spent more; a perfect router could save {pct(h.oracleSaving)}.
              </p>
            </div>
            <div className="panel p-2">
              <table className="w-full text-sm">
                <caption className="px-3 pb-2 pt-2 text-left text-[0.8rem] text-ink-3">Preregistered hypotheses and outcomes</caption>
                <tbody>
                  {paper2.hypotheses.map((x) => (
                    <tr key={x.id} className="border-b border-line/70 align-top">
                      <td className="px-3 py-2.5 font-mono text-xs font-semibold text-ink">{x.id}</td>
                      <td className="px-3 py-2.5">
                        <p className="text-[0.85rem] font-medium leading-5 text-ink">{x.claim}</p>
                        <p className="mt-1 text-[0.8rem] leading-5 text-ink-3">
                          {x.statistic}. {x.outcome}.
                        </p>
                      </td>
                      <td className="px-3 py-2.5 text-right">
                        <Badge tone={x.supported ? "good" : "neutral"}>{x.supported ? "supported" : "not supported"}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div className="mt-10">
            <FigureGallery figures={figures.filter((f) => f.paper === "paper2")} />
          </div>
        </Section>

        <Section className="border-t border-line" title="How to cite" lede="Both papers are not yet published. Please cite them as below and check back for the final references.">
          <div className="grid gap-4 md:grid-cols-2">
            {[meta.sources.paper1, meta.sources.paper2].map((p) => (
              <div key={p.title} className="panel p-5 font-mono text-[0.8rem] leading-6 text-ink-2">
                {p.authors}. {p.title}. {p.status === "Under review" ? "Manuscript under review" : "Manuscript in preparation"}, 2026.
              </div>
            ))}
          </div>
          <Callout className="mt-6" title="Reproducibility">
            Each paper ships a reproducibility bundle with the frozen item sets, raw energy blocks, per-request logs, analysis scripts and a SHA-256 manifest;
            re-running the analysis from the bundle reproduces the paper&apos;s tables. The platform&apos;s registry is rebuilt from the same outputs by{" "}
            <code className="text-xs">backend/research/build_registry.py</code>.
          </Callout>
        </Section>
      </div>
    </>
  );
}
