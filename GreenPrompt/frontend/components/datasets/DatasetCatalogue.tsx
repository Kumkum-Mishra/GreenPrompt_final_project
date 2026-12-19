"use client";

import { useState } from "react";
import { Archive, Download, FileText } from "lucide-react";
import Badge from "@/components/ui/Badge";
import CopyButton from "@/components/ui/CopyButton";
import { Segmented } from "@/components/ui/Controls";
import { bytes, int } from "@/lib/format";
import { registry } from "@/lib/registry";
import type { DatasetCard } from "@/types/research";

type Group = "all" | DatasetCard["group"];

const GROUP: Record<DatasetCard["group"], { label: string; tone: "accent" | "dense" | "neutral" }> = {
  paper2: { label: "Paper 2", tone: "accent" },
  paper1: { label: "Paper 1", tone: "dense" },
  legacy: { label: "Legacy", tone: "neutral" },
};

const TASK_NAMES: Record<string, string> = { gsm8k: "GSM8K", mmlu: "MMLU", squad: "SQuAD", mbpp: "MBPP" };

export default function DatasetCatalogue() {
  const [group, setGroup] = useState<Group>("all");
  const list = registry.datasets.filter((d) => group === "all" || d.group === group);
  const count = (g: DatasetCard["group"]) => registry.datasets.filter((d) => d.group === g).length;
  return (
    <div className="space-y-6">
      <Segmented
        label="Filter datasets"
        value={group}
        onChange={setGroup}
        options={[
          { value: "all", label: `All (${registry.datasets.length})` },
          { value: "paper2", label: `Paper 2 (${count("paper2")})` },
          { value: "paper1", label: `Paper 1 (${count("paper1")})` },
          { value: "legacy", label: `Legacy (${count("legacy")})` },
        ]}
      />
      <div className="grid gap-5 lg:grid-cols-2">
        {list.map((d) => (
          <article key={d.id} id={d.id} className={`panel scroll-mt-24 flex flex-col ${d.group === "legacy" ? "bg-surface-2/60" : ""}`}>
            <header className="flex items-start justify-between gap-3 border-b border-line px-5 py-4">
              <div className="flex min-w-0 gap-3">
                <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-line bg-surface-2 text-ink-3">
                  {d.group === "legacy" ? <Archive aria-hidden className="h-4 w-4" /> : <FileText aria-hidden className="h-4 w-4" />}
                </span>
                <div className="min-w-0">
                  <h3 className="font-sans text-[0.95rem] font-semibold leading-6 text-ink">{d.title}</h3>
                  <p className="num mt-0.5 font-mono text-xs text-ink-3">
                    {int(d.rows)} {d.unit}
                  </p>
                </div>
              </div>
              <Badge tone={GROUP[d.group].tone}>{GROUP[d.group].label}</Badge>
            </header>
            <div className="flex-1 space-y-4 px-5 py-4">
              <p className="text-[0.88rem] leading-6 text-ink-2">{d.summary}</p>
              {d.legacy_note && <p className="rounded-md border border-warn/30 bg-warn/[0.06] px-3 py-2 text-[0.8rem] leading-5 text-ink-2">{d.legacy_note}</p>}
              {d.task_counts && (
                <div className="flex flex-wrap gap-1.5">
                  {Object.entries(d.task_counts).map(([t, n]) => (
                    <Badge key={t}>
                      {TASK_NAMES[t] ?? t} · {n}
                    </Badge>
                  ))}
                </div>
              )}
              <dl className="grid grid-cols-[6.5rem_1fr] gap-x-3 gap-y-2 text-[0.8rem] leading-5">
                <dt className="text-ink-3">Collected</dt>
                <dd className="text-ink-2">{d.collected}</dd>
                <dt className="text-ink-3">Used by</dt>
                <dd className="text-ink-2">{d.used_by.length ? d.used_by.join(", ") : "not used by the platform"}</dd>
                <dt className="text-ink-3">Limits</dt>
                <dd className="text-ink-2">{d.limits}</dd>
                <dt className="text-ink-3">Licence</dt>
                <dd className="text-ink-2">{d.licence}</dd>
              </dl>
            </div>
            <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-3">
              {d.file ? (
                <>
                  <a href={d.file} download className="inline-flex items-center gap-1.5 text-sm font-medium text-accent hover:underline">
                    <Download aria-hidden className="h-4 w-4" /> {d.file.split("/").pop()}
                    {d.bytes && <span className="text-xs font-normal text-ink-3">({bytes(d.bytes)})</span>}
                  </a>
                  {d.sha256 && (
                    <span className="flex items-center gap-2">
                      <code className="text-2xs text-ink-3" title={d.sha256}>
                        sha256 {d.sha256.slice(0, 12)}…
                      </code>
                      <CopyButton text={d.sha256} label="Hash" />
                    </span>
                  )}
                </>
              ) : (
                <span className="text-xs text-ink-3">Not offered for download</span>
              )}
            </footer>
          </article>
        ))}
      </div>
    </div>
  );
}
