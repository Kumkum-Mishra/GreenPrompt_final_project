import type { Metadata } from "next";
import CascadeCalculator from "@/components/models/CascadeCalculator";
import ModelsExplorer from "@/components/models/ModelsExplorer";
import ParamsChart from "@/components/models/ParamsChart";
import PoliciesChart from "@/components/models/PoliciesChart";
import RankSlope from "@/components/models/RankSlope";
import VerbosityChart from "@/components/models/VerbosityChart";
import Callout from "@/components/ui/Callout";
import Section, { PageHeader } from "@/components/ui/Section";
import { headline, registry } from "@/lib/registry";
import { pct, times } from "@/lib/format";

export const metadata: Metadata = {
  title: "Models",
  description: "Choose a language model by measured energy per correct answer across 14 open models and four tasks.",
};

export default function ModelsPage() {
  const h = headline();
  const { meta } = registry;
  return (
    <>
      <PageHeader
        eyebrow="Model selection"
        title="Choose a model by energy per correct answer"
        lede={
          <>
            Fourteen open models answered the same {h.items} items on one A100. Energy per correct answer varied {times(h.spread)} while accuracy
            only ranged from {pct(h.accMin)} to {pct(h.accMax)}. Pick a task and an accuracy bar; the platform picks the cheapest model that clears it.
          </>
        }
      />
      <div className="container">
        <Section className="pt-10">
          <ModelsExplorer />
          <Callout className="mt-6">
            Measured on {meta.hardware}. Recommendations use all 200 items per task; Paper 2&apos;s policy evaluation fitted on one half and tested on
            the other, so its code pick (qwen3:30b-a3b) differs from the full-data pick here. On other hardware the ranking can change: measure on your
            own task before you commit.
          </Callout>
        </Section>

        <Section
          id="catalogue"
          eyebrow="Finding 1"
          title="Catalogue scores do not find efficient models"
          lede="A composite of public price and context, the kind of score the old platform used, barely agreed with measured energy per correct answer. Price did not track energy either."
        >
          <RankSlope />
        </Section>

        <Section
          id="size"
          eyebrow="Finding 2"
          title="Active parameters set the cost of a token; answer length sets the cost of an answer"
          lede="Mixture-of-experts models pay per token like their active size, so the two in the pool were among both the most accurate and the cheapest. But a cheap token does not make a cheap answer: verbose models spend more per correct answer."
        >
          <div className="grid gap-6 lg:grid-cols-2">
            <ParamsChart />
            <VerbosityChart />
          </div>
        </Section>

        <Section
          id="policies"
          eyebrow="Finding 3"
          title="Realistic routing rarely beats one efficient model"
          lede="Policies were fitted on half of the items and tested on the other half. Against an efficient baseline, routing either lost accuracy or spent more. The oracle shows what a perfect per-item router could save."
        >
          <PoliciesChart />
        </Section>

        <Section
          id="cascade"
          eyebrow="Tool"
          title="Will a cascade save energy?"
          lede="An agreement cascade only pays if the large model is called rarely enough. The break-even rate q* comes from three measured energies, before anything is deployed."
        >
          <CascadeCalculator />
        </Section>
      </div>
    </>
  );
}
