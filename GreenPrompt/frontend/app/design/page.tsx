import type { Metadata } from "next";
import Badge from "@/components/ui/Badge";
import Button, { ButtonLink } from "@/components/ui/Button";
import Callout from "@/components/ui/Callout";
import Equation from "@/components/ui/Equation";
import Panel from "@/components/ui/Panel";
import Section, { PageHeader } from "@/components/ui/Section";
import SourceNote from "@/components/ui/SourceNote";
import StatTile from "@/components/ui/StatTile";
import Demo from "./Demo";

export const metadata: Metadata = { title: "Design system", robots: { index: false } };

const swatches: [string, string][] = [
  ["bg-bg", "Page"],
  ["bg-surface", "Surface"],
  ["bg-surface-2", "Surface 2"],
  ["bg-line", "Hairline"],
  ["bg-ink", "Ink"],
  ["bg-ink-2", "Ink 2"],
  ["bg-ink-3", "Ink 3"],
  ["bg-accent", "Accent"],
  ["bg-dense", "Series 1 · dense"],
  ["bg-moe", "Series 2 · MoE"],
  ["bg-series-3", "Series 3"],
  ["bg-series-4", "Series 4"],
  ["bg-good", "Good"],
  ["bg-warn", "Warning"],
  ["bg-bad", "Critical"],
];

export default function DesignPage() {
  return (
    <>
      <PageHeader eyebrow="Internal" title="Design system" lede="Every component of the platform in one place. Switch the theme in the navigation bar to check dark mode." />
      <div className="container">
        <Section title="Colour" lede="Tokens are CSS variables; series colours are the validated categorical slots.">
          <div className="grid grid-cols-3 gap-3 sm:grid-cols-5">
            {swatches.map(([k, name]) => (
              <div key={k} className="panel overflow-hidden">
                <div className={`h-12 border-b border-line ${k}`} />
                <p className="px-3 py-2 text-xs text-ink-2">{name}</p>
              </div>
            ))}
          </div>
        </Section>
        <Section title="Type">
          <div className="space-y-3">
            <h1 className="text-5xl font-semibold">Energy per correct answer</h1>
            <h2 className="text-2xl font-semibold">Section heading in Source Serif</h2>
            <p className="prose-body">
              Body text in Inter. An output token cost <strong>22–41 times</strong> an input token across the 14 measured models, so the length of
              the answer, not the prompt, sets the energy of most requests.
            </p>
            <p className="font-mono text-sm text-ink-2">Prompts, tokens and numbers in JetBrains Mono: 3x + 7 = 22</p>
          </div>
        </Section>
        <Section title="Buttons, badges, callouts">
          <div className="flex flex-wrap items-center gap-3">
            <Button>Estimate</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="ghost">Ghost</Button>
            <ButtonLink href="/optimizer" size="sm">
              Link button
            </ButtonLink>
            <Badge>Neutral</Badge>
            <Badge tone="accent">Recommended</Badge>
            <Badge tone="good">Safe</Badge>
            <Badge tone="warn">Consider</Badge>
            <Badge tone="bad">Avoid</Badge>
            <Badge tone="dense">Dense</Badge>
            <Badge tone="moe">MoE</Badge>
          </div>
          <div className="mt-6 grid gap-3 md:grid-cols-2">
            <Callout>Estimates are for an NVIDIA A100 and GPU board energy only.</Callout>
            <Callout tone="warn" title="Not measured">
              Open-ended writing was not measured; the answer length is a pooled estimate.
            </Callout>
            <Callout tone="tip">Ask for a shorter answer first: it is the largest lever.</Callout>
            <Callout tone="good">Numbers, code, quotes and names are unchanged.</Callout>
          </div>
        </Section>
        <Section title="Stat tiles and panels">
          <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
            <StatTile value="22–41" unit="×" label="Output vs input token energy" source="Paper 2, Table 4" href="/datasets#p2-coefficients" />
            <StatTile value="7.4" unit="×" label="Spread in energy per correct answer" />
            <StatTile value="0.21" label="Catalogue score vs measured energy (τ)" />
            <StatTile value="56" unit="%" label="Oracle routing headroom" />
          </div>
          <Panel className="mt-8" title="Panel title" subtitle="Panel subtitle" actions={<Badge tone="accent">Live</Badge>}>
            <Equation tex="E = e_0 + c_p T_{in} + c_d T_{out} + c_x T_{in} T_{out}" label="1" />
            <SourceNote dataset="p2-coefficients" className="mt-3">
              Paper 2, Equation 1
            </SourceNote>
          </Panel>
        </Section>
        <Section title="Controls, table and chart">
          <Demo />
        </Section>
      </div>
    </>
  );
}
