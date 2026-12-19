import type { Metadata } from "next";
import { Suspense } from "react";
import Optimizer from "@/components/optimizer/Optimizer";
import { PageHeader } from "@/components/ui/Section";

export const metadata: Metadata = {
  title: "Optimizer",
  description: "Estimate the energy of a prompt and find the change that actually saves energy.",
};

export default function OptimizerPage() {
  return (
    <>
      <PageHeader
        eyebrow="Optimizer"
        title="Find the change that actually saves energy"
        lede="An output token costs 22–41 times an input token, so the length of the answer usually matters far more than the wording of the prompt. Paste a prompt to see its estimated energy and the levers ranked by measured effect."
      />
      <div className="container py-10">
        <Suspense fallback={<div className="h-96" />}>
          <Optimizer />
        </Suspense>
      </div>
    </>
  );
}
