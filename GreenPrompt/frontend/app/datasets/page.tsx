import type { Metadata } from "next";
import DatasetCatalogue from "@/components/datasets/DatasetCatalogue";
import Callout from "@/components/ui/Callout";
import Section, { PageHeader } from "@/components/ui/Section";
import StatTile from "@/components/ui/StatTile";
import { int } from "@/lib/format";
import { registry } from "@/lib/registry";

export const metadata: Metadata = {
  title: "Datasets",
  description: "Every dataset behind the platform: measured energy coefficients, benchmark items, graded answers, policies and the legacy prototype data.",
};

export default function DatasetsPage() {
  const d = registry.datasets;
  const graded = d.find((x) => x.id === "p2-graded")!;
  const blocks = 7168;
  return (
    <>
      <PageHeader
        eyebrow="Datasets"
        title="The data behind every number"
        lede="Each figure on this site is computed from one of these files. Paper 1 and Paper 2 data come from preregistered, frozen analyses; the prototype's datasets are kept and marked as legacy."
      />
      <div className="container">
        <Section className="pb-6">
          <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
            <StatTile value="14" label="Open models measured" detail="3B to 32B, dense and mixture-of-experts" />
            <StatTile value={int(registry.paper2.summary.items)} label="Frozen benchmark items" detail="GSM8K, MMLU, SQuAD, MBPP" />
            <StatTile value={int(graded.rows)} label="Graded answers" detail="One grading script for every model" />
            <StatTile value={int(blocks)} label="Energy blocks in Paper 1, E4" detail="Each at least 3 s and 5 requests" />
          </div>
        </Section>
        <Section className="pt-4">
          <DatasetCatalogue />
          <Callout className="mt-8" title="How the numbers were measured">
            {registry.meta.meter}. Hardware: {registry.meta.hardware}. The registry the site reads was built on {registry.meta.generated} by{" "}
            <code className="text-xs">backend/research/build_registry.py</code> directly from the frozen experiment outputs; the full reproducibility bundles
            are released with each paper.
          </Callout>
        </Section>
      </div>
    </>
  );
}
