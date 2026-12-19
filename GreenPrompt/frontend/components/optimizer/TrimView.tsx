import { ShieldCheck } from "lucide-react";
import Panel from "@/components/ui/Panel";
import CopyButton from "@/components/ui/CopyButton";
import { wordDiff } from "@/lib/diff";
import type { AnalyzeResponse } from "@/types/api";

export default function TrimView({ trim, promptTokens }: { trim: AnalyzeResponse["trim"]; promptTokens: number }) {
  const parts = wordDiff(trim.original, trim.trimmed);
  return (
    <Panel
      title="Safe trim"
      subtitle={
        trim.changed
          ? `${promptTokens - trim.tokens} token${promptTokens - trim.tokens === 1 ? "" : "s"} removed: ${trim.removed.join(", ")}`
          : "Nothing could be removed without changing the meaning."
      }
      actions={trim.changed ? <CopyButton text={trim.trimmed} label="Copy trimmed" /> : undefined}
    >
      <p className="whitespace-pre-wrap break-words font-mono text-[0.82rem] leading-6 text-ink-2">
        {parts.map((p, i) =>
          p.type === "same" ? (
            <span key={i}>{p.text}</span>
          ) : p.type === "removed" ? (
            <del key={i} className="rounded-sm bg-bad/10 text-bad decoration-bad/60">
              {p.text}
            </del>
          ) : (
            <ins key={i} className="rounded-sm bg-good/10 text-good no-underline">
              {p.text}
            </ins>
          )
        )}
      </p>
      <p className="mt-4 flex items-start gap-2 text-xs text-ink-3">
        <ShieldCheck aria-hidden className="mt-0.5 h-3.5 w-3.5 shrink-0 text-good" />
        Meaning guard: numbers, expressions, code, quotes, links, names, negations and question words must be unchanged, or the change is dropped.
        {trim.rejected.length > 0 && ` Dropped here: ${trim.rejected.join("; ")}.`}
      </p>
    </Panel>
  );
}
