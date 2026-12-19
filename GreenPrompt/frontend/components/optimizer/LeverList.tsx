import { ArrowRight, Ban, Check, CircleSlash, Minus, Sparkles } from "lucide-react";
import Badge, { type Tone } from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import CopyButton from "@/components/ui/CopyButton";
import { joules, share } from "@/lib/format";
import type { Lever, LeverStatus } from "@/types/api";
import { cn } from "@/utils/cn";

const STATUS: Record<LeverStatus, { label: string; tone: Tone; icon: typeof Check }> = {
  recommended: { label: "Recommended", tone: "accent", icon: Sparkles },
  safe: { label: "Safe", tone: "good", icon: Check },
  consider: { label: "Consider", tone: "warn", icon: Minus },
  not_worth: { label: "Not worth it", tone: "neutral", icon: CircleSlash },
  avoid: { label: "Avoid", tone: "bad", icon: Ban },
};

export default function LeverList({
  levers,
  totalJ,
  onApplyOutputControl,
  onUseTrim,
}: {
  levers: Lever[];
  totalJ: number;
  onApplyOutputControl: (lever: Lever) => void;
  onUseTrim: () => void;
}) {
  return (
    <section className="panel" aria-label="What saves energy">
      <header className="border-b border-line px-5 py-3.5">
        <h3 className="font-sans text-[0.95rem] font-semibold text-ink">What will save energy for this prompt</h3>
        <p className="mt-0.5 text-[0.8rem] text-ink-3">Ranked by the rules measured in Paper 1. Savings are per request on the selected model.</p>
      </header>
      <ol className="divide-y divide-line">
        {levers.map((lv, i) => {
          const s = STATUS[lv.status];
          const Icon = s.icon;
          const positive = lv.saving_j !== null && lv.saving_j > 0;
          return (
            <li key={lv.id} className={cn("grid gap-4 px-5 py-4 md:grid-cols-[1fr_9rem]", lv.status === "avoid" && "bg-bad/[0.025]")}>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="num font-mono text-xs text-ink-3">{i + 1}</span>
                  <h4 className="font-sans text-sm font-semibold text-ink">{lv.title}</h4>
                  <Badge tone={s.tone} icon={<Icon aria-hidden className="h-3 w-3" />}>
                    {s.label}
                  </Badge>
                </div>
                <p className="mt-1.5 text-[0.85rem] leading-6 text-ink-2">{lv.detail}</p>
                {(lv.status === "recommended" || lv.status === "consider" || lv.status === "safe") && (
                  <div className="mt-2.5 flex flex-wrap items-center gap-2">
                    {lv.id === "output_control" && (
                      <>
                        <code className="rounded border border-line bg-surface-2 px-2 py-1 text-xs text-ink">{lv.action}</code>
                        <CopyButton text={lv.action} />
                        <Button size="sm" variant="secondary" onClick={() => onApplyOutputControl(lv)}>
                          Apply <ArrowRight aria-hidden className="h-3.5 w-3.5" />
                        </Button>
                      </>
                    )}
                    {lv.id === "trim" && (
                      <Button size="sm" variant="secondary" onClick={onUseTrim}>
                        Use trimmed prompt <ArrowRight aria-hidden className="h-3.5 w-3.5" />
                      </Button>
                    )}
                  </div>
                )}
                <p className="mt-2 text-2xs text-ink-3">
                  Accuracy risk: {lv.accuracy_risk} · {lv.evidence}
                </p>
              </div>
              <div className="md:text-right">
                {lv.saving_j === null ? (
                  <p className="text-sm font-semibold text-bad">never pays</p>
                ) : (
                  <>
                    <p className={cn("num font-mono text-lg font-semibold", positive ? "text-good" : "text-ink-3")}>
                      {positive ? "−" : lv.saving_j < 0 ? "+" : ""}
                      {joules(Math.abs(lv.saving_j))}
                    </p>
                    <p className="num text-xs text-ink-3">
                      {positive ? `${share(lv.saving_j / totalJ)} less` : lv.saving_j < 0 ? "costs energy" : "no change"}
                    </p>
                  </>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
