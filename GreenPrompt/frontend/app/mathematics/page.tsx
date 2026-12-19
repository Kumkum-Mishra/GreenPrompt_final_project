import type { Metadata } from "next";
import Link from "next/link";
import BreakEvenCalculator from "@/components/math/BreakEvenCalculator";
import EnergyCalculator from "@/components/math/EnergyCalculator";
import { GcsScatter, PredictorChart, RatioChart } from "@/components/math/PredictorCharts";
import RegimeMap from "@/components/math/RegimeMap";
import ValidationChart from "@/components/math/ValidationChart";
import Badge from "@/components/ui/Badge";
import Callout from "@/components/ui/Callout";
import Equation, { Tex } from "@/components/ui/Equation";
import { PageHeader } from "@/components/ui/Section";
import SourceNote from "@/components/ui/SourceNote";
import { int, joules, pct, sig } from "@/lib/format";
import { getModel, registry } from "@/lib/registry";

export const metadata: Metadata = {
  title: "Mathematics",
  description: "The energy model, energy per correct answer, output control, compression break-even and cascade break-even, with live calculators.",
};

const TOC = [
  ["energy", "1. Energy of one request"],
  ["output", "2. Why the answer dominates"],
  ["correct", "3. Energy per correct answer"],
  ["control", "4. Output control"],
  ["compression", "5. Compression break-even"],
  ["cascade", "6. Cascade break-even"],
  ["catalogue", "7. Why catalogue scores fail"],
  ["legacy", "8. Superseded formulas"],
  ["limits", "Assumptions and limits"],
];

function Block({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-24 border-b border-line py-12 last:border-0">
      <h2 className="text-[1.6rem] font-semibold">{title}</h2>
      <div className="mt-5 space-y-6">{children}</div>
    </section>
  );
}

function EqPanel({ tex, label, children }: { tex: string; label: string; children?: React.ReactNode }) {
  return (
    <div className="panel px-5 py-4">
      <Equation tex={tex} label={label} />
      {children && <div className="mt-3 border-t border-line pt-3 text-[0.85rem] leading-6 text-ink-2">{children}</div>}
    </div>
  );
}

export default function MathematicsPage() {
  const granite = getModel("granite4.2:8b");
  const llama31 = getModel("llama3.1:8b");
  const oc = registry.paper1.output_control;
  const tau = registry.paper2.mcdm.method_tau;
  const methods = Object.keys(tau);
  const methodName: Record<string, string> = { saw_minmax: "SAW (min-max)", saw_log: "SAW (log)", saw_rank: "SAW (rank)", topsis: "TOPSIS", vikor: "VIKOR" };
  const h1 = registry.paper2.hypotheses.find((h) => h.id === "H1")!;
  const h1b = registry.paper2.hypotheses.find((h) => h.id === "H1b")!;

  return (
    <>
      <PageHeader
        eyebrow="Mathematics"
        title="The equations behind every number"
        lede="Five short formulas, each fitted or tested on measured data. Every calculator on this page uses the same coefficients as the Optimizer."
      />
      <div className="container grid gap-10 lg:grid-cols-[200px_minmax(0,1fr)]">
        <nav aria-label="On this page" className="hidden lg:block">
          <ul className="sticky top-24 space-y-1.5 py-12 text-[0.8rem]">
            {TOC.map(([id, label]) => (
              <li key={id}>
                <a href={`#${id}`} className="block text-ink-3 hover:text-ink">
                  {label}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        <div className="min-w-0">
          <Block id="energy" title="1. Energy of one request">
            <p className="prose-body">
              The GPU energy of a request is a fixed cost plus a cost per prompt token, a cost per answer token and a small interaction term (attention
              over a longer context makes each generated token slightly dearer). The four coefficients were fitted per model on 18 calibration blocks
              that varied prompt and answer length independently.
            </p>
            <EqPanel tex="E = e_0 + c_p\,T_{in} + c_d\,T_{out} + c_x\,T_{in}\,T_{out}" label="1">
              <Tex>{"E"}</Tex> joules per request (board energy, net of idle) · <Tex>{"T_{in}, T_{out}"}</Tex> prompt and answer tokens ·{" "}
              <Tex>{"c_p"}</Tex> J per input token (prefill) · <Tex>{"c_d"}</Tex> J per output token (decode) · <Tex>{"c_x"}</Tex> interaction ·{" "}
              <Tex>{"e_0"}</Tex> fixed cost, which can fit slightly negative.
            </EqPanel>
            <EnergyCalculator />
            <ValidationChart />
          </Block>

          <Block id="output" title="2. Why the answer dominates">
            <p className="prose-body">
              Prefill reads the whole prompt in one parallel pass; decoding produces the answer one token at a time and must read the model weights from memory at every
              step. Across the 14 models an output token cost <strong>22–41 times</strong> an input token. That is why counting prompt tokens, which is
              what the old Green Carbon Score did, cannot predict energy.
            </p>
            <div className="grid gap-6 xl:grid-cols-2">
              <RatioChart />
              <PredictorChart />
            </div>
            <div className="grid gap-6 md:grid-cols-2">
              <GcsScatter x="gcs" />
              <GcsScatter x="t_out" />
            </div>
          </Block>

          <Block id="correct" title="3. Energy per correct answer">
            <p className="prose-body">
              A request that returns a wrong answer still costs energy. Dividing total energy by the number of correct answers puts accuracy and cost on one
              scale, and it is the quantity the Models page ranks.
            </p>
            <EqPanel tex="E_{correct} = \frac{\sum_{i} E_i}{\sum_{i} y_i} = \frac{\bar E}{\text{accuracy}}" label="2">
              <Tex>{"y_i = 1"}</Tex> if item <Tex>{"i"}</Tex> was answered correctly. Two models can differ in <Tex>{"E_{correct}"}</Tex> for three reasons:
              cost per token, answer length (verbosity) and accuracy.
            </EqPanel>
            <div className="panel p-5">
              <p className="text-sm font-semibold text-ink">Worked example: similar token cost, different answer cost</p>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-line-strong text-2xs uppercase tracking-wider text-ink-3">
                      <th className="py-2 text-left font-semibold">Model</th>
                      <th className="py-2 text-right font-semibold">c_d (J/token)</th>
                      <th className="py-2 text-right font-semibold">Answer tokens</th>
                      <th className="py-2 text-right font-semibold">Accuracy</th>
                      <th className="py-2 text-right font-semibold">E per request</th>
                      <th className="py-2 text-right font-semibold">E per correct</th>
                    </tr>
                  </thead>
                  <tbody className="num">
                    {[llama31, granite].map((m) => (
                      <tr key={m.id} className="border-b border-line/70">
                        <td className="py-2 font-medium text-ink">{m.label}</td>
                        <td className="py-2 text-right">{sig(m.coefficients.c_d[0], 2)}</td>
                        <td className="py-2 text-right">{int(m.tasks.pooled.output_tokens_mean)}</td>
                        <td className="py-2 text-right">{pct(m.tasks.pooled.accuracy, 1)}</td>
                        <td className="py-2 text-right">{joules(m.tasks.pooled.energy_per_request_j)}</td>
                        <td className="py-2 text-right font-semibold text-ink">{joules(m.tasks.pooled.energy_per_correct_j)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mt-3 text-[0.85rem] leading-6 text-ink-2">
                The two 8B models cost about the same per token, yet {granite.label} writes{" "}
                {(granite.tasks.pooled.output_tokens_mean / llama31.tasks.pooled.output_tokens_mean).toFixed(1)}× longer answers and spends{" "}
                {(granite.tasks.pooled.energy_per_correct_j / llama31.tasks.pooled.energy_per_correct_j).toFixed(1)}× as much per correct answer. A
                per-token energy label would call them equal.
              </p>
              <SourceNote dataset="p2-model-task" className="mt-3">
                Paper 2, pooled over 800 items
              </SourceNote>
            </div>
          </Block>

          <Block id="control" title="4. Output control">
            <p className="prose-body">
              Asking for a shorter answer removes output tokens, the expensive kind. The saving follows directly from Equation 1, and it does not need a
              compressor that itself costs energy.
            </p>
            <EqPanel tex="\Delta E = \left(c_d + c_x\,T_{in}\right)\Delta T_{out}" label="3">
              Paper 1 measured this with a task-matched instruction: answers on SQuAD became {Math.abs(oc.A.output_token_change_pct[1]).toFixed(0)}–
              {Math.abs(oc.A.output_token_change_pct[0]).toFixed(0)}% shorter and energy fell {oc.A.energy_saving_pct[0].toFixed(0)}–
              {oc.A.energy_saving_pct[1].toFixed(0)}%; on GSM8K without examples energy fell {oc.B_zero_shot.energy_saving_pct[0].toFixed(0)}–
              {oc.B_zero_shot.energy_saving_pct[1].toFixed(0)}%. Accuracy changed by {oc.A.accuracy_change_pp[0].toFixed(0)} to +
              {oc.A.accuracy_change_pp[1].toFixed(0)} pp and {oc.B_zero_shot.accuracy_change_pp[0].toFixed(0)} to +
              {oc.B_zero_shot.accuracy_change_pp[1].toFixed(0)} pp, so check accuracy on your own task.
            </EqPanel>
            <RegimeMap />
          </Block>

          <Block id="compression" title="5. Compression break-even">
            <p className="prose-body">
              A compressor removes a share <Tex>{"r"}</Tex> of the compressible prompt, but running it costs <Tex>{"a + bL"}</Tex> joules, and compressed
              prompts often produce slightly longer answers. Compression only pays above a break-even length.
            </p>
            <div className="grid gap-4 md:grid-cols-2">
              <EqPanel tex="S(L) = c_p\,r\,L - (a + bL) - c_d\,\Delta T_{out}" label="4">
                Net saving for <Tex>{"L"}</Tex> compressible tokens.
              </EqPanel>
              <EqPanel tex="L^{*} = \frac{a + c_d\,\Delta T_{out}}{c_p\,r - b},\qquad L^{*} = \infty \text{ if } c_p r \le b" label="5">
                Rebound: <Tex>{"R = \\frac{c_d\\,\\Delta T_{out}}{c_p\\,|\\Delta T_{in}|}"}</Tex>; <Tex>{"R > 1"}</Tex> cancels the whole input saving.
              </EqPanel>
            </div>
            <BreakEvenCalculator />
            <Callout tone="warn" title="Why the platform no longer rewrites prompts with FLAN-T5">
              The fine-tuned rewriter costs {sig(registry.paper1.compressors.find((c) => c.id === "ft_v2")!.b_j_per_token[0], 2)} J per token to run but
              removes only {pct(registry.paper1.compressors.find((c) => c.id === "ft_v2")!.ratio_removed)} of tokens, so <Tex>{"c_p r < b"}</Tex> on every
              model: it never pays. LLMLingua-2 pays only above a few hundred to a few thousand tokens and cost 15–26 pp of accuracy on SQuAD.
            </Callout>
          </Block>

          <Block id="cascade" title="6. Cascade break-even">
            <p className="prose-body">
              An agreement cascade runs two cheap models and calls the large model only when they disagree, at escalation rate <Tex>{"q"}</Tex>.
            </p>
            <EqPanel tex="E_{cascade} = E_{s1} + E_{s2} + q\,E_L \;<\; E_L \iff q < q^{*} = 1 - \frac{E_{s1} + E_{s2}}{E_L}" label="6">
              If the two cheap models together cost more than the large one, <Tex>{"q^*"}</Tex> is negative and no cascade can pay. In Paper 2 the rule,
              computed on the calibration half, predicted the sign of the saving on the test half in all eight cascades.{" "}
              <Link href="/models#cascade" className="link">
                Open the cascade calculator
              </Link>
              .
            </EqPanel>
          </Block>

          <Block id="catalogue" title="7. Why catalogue scores fail">
            <p className="prose-body">
              Multi-criteria scores such as the old GMES add normalised attributes with weights. The arithmetic is fine; the inputs are the problem.
            </p>
            <EqPanel tex="S_m = \sum_k w_k\,\tilde x_{mk},\qquad \sum_k w_k = 1" label="7">
              With catalogue inputs (price and context) the score agreed weakly with energy per correct answer ({h1.statistic}). With locally measured speed
              and latency it rose to {h1b.statistic.replace("Kendall tau = ", "τ = ")}. With measured energy and accuracy, all five methods picked the same
              model.
            </EqPanel>
            <div className="panel overflow-x-auto p-5">
              <p className="mb-3 text-sm font-semibold text-ink">Agreement between five methods using measured inputs (Kendall τ)</p>
              <table className="text-sm">
                <thead>
                  <tr>
                    <th />
                    {methods.map((m) => (
                      <th key={m} className="px-2 pb-2 text-2xs font-semibold uppercase tracking-wider text-ink-3">
                        {methodName[m]}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="num">
                  {methods.map((r) => (
                    <tr key={r}>
                      <th className="pr-3 text-left text-2xs font-semibold uppercase tracking-wider text-ink-3">{methodName[r]}</th>
                      {methods.map((c) => (
                        <td key={c} className="p-0.5">
                          <span
                            className="block w-20 rounded-sm py-1.5 text-center text-xs font-medium"
                            style={{ background: `rgb(var(--series-1) / ${0.12 + tau[r][c] * 0.6})`, color: tau[r][c] > 0.7 ? "white" : "rgb(var(--ink))" }}
                          >
                            {tau[r][c].toFixed(2)}
                          </span>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3 text-[0.8rem] text-ink-3">
                Top choice of every method: {Array.from(new Set(Object.values(registry.paper2.summary.mcdm_top1))).join(", ")}.
              </p>
              <SourceNote dataset="p2-model-task" className="mt-2">
                Paper 2, MCDM robustness analysis
              </SourceNote>
            </div>
          </Block>

          <Block id="legacy" title="8. Superseded formulas">
            <p className="prose-body">The first version of the platform used the formulas below. They are kept for transparency; the papers showed why each was replaced.</p>
            <details className="panel group px-5 py-4">
              <summary className="flex cursor-pointer select-none items-center justify-between text-sm font-semibold text-ink">
                Green Carbon Score (GCS) <Badge tone="bad">superseded</Badge>
              </summary>
              <div className="mt-4 space-y-3">
                <Equation tex="GCS = T_{in} \times w_{style} \times w_{task} \times K,\qquad K = 10^{-5}" />
                <p className="text-[0.85rem] leading-6 text-ink-2">
                  Counts prompt tokens only and has no unit. Paper 1 found it explained 5–7% of the variation in measured energy, against 99.9% for output
                  tokens (Section 2).
                </p>
              </div>
            </details>
            <details className="panel group px-5 py-4">
              <summary className="flex cursor-pointer select-none items-center justify-between text-sm font-semibold text-ink">
                GMES and DGMES model scores <Badge tone="bad">superseded</Badge>
              </summary>
              <div className="mt-4 space-y-3">
                <Equation tex="GMES = \tfrac14\left(\text{Speed} + \text{Latency} + \text{Context} + \text{CostEfficiency}\right)" />
                <Equation tex="DGMES = w_S\,\text{Speed} + w_L\,\text{Latency} + w_C\,\text{Context} + w_E\,\text{CostEfficiency},\quad w_i = P_i / \textstyle\sum P" />
                <p className="text-[0.85rem] leading-6 text-ink-2">
                  Attributes came from a scraped catalogue that is no longer available (348 of 770 rows duplicated); the weights came from prompt keywords
                  and contained no accuracy term. In Paper 2, DGMES saved 49% of energy only by losing 17 pp of accuracy, and the catalogue score agreed with
                  measured energy at τ = 0.21.
                </p>
              </div>
            </details>
          </Block>

          <Block id="limits" title="Assumptions and limits">
            <ul className="prose-body list-disc space-y-2 pl-5">
              <li>One GPU type (NVIDIA A100-PCIE-40GB), one runtime (Ollama 0.40.22), 4-bit models, one request at a time. Batched serving changes the coefficients.</li>
              <li>GPU board energy only, net of idle: host CPU, memory, cooling and network are excluded. CO₂e is a unit conversion with a grid intensity you choose.</li>
              <li>Token counts in the Optimizer use one tokenizer (cl100k); each model&apos;s own tokenizer differs by roughly 10–20%.</li>
              <li>Accuracy was measured on four public benchmarks. Open-ended writing, translation and images were not measured.</li>
              <li>Both papers are under review; numbers come from their frozen, preregistered analyses.</li>
            </ul>
          </Block>
        </div>
      </div>
    </>
  );
}
