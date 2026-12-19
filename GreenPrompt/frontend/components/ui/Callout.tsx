import type { ReactNode } from "react";
import { AlertTriangle, Info, Lightbulb, ShieldCheck } from "lucide-react";
import { cn } from "@/utils/cn";

type Tone = "info" | "warn" | "tip" | "good";

const styles: Record<Tone, { cls: string; icon: typeof Info; label: string }> = {
  info: { cls: "border-line-strong bg-surface-2", icon: Info, label: "Note" },
  warn: { cls: "border-warn/40 bg-warn/[0.07]", icon: AlertTriangle, label: "Caution" },
  tip: { cls: "border-accent/30 bg-accent-soft/60", icon: Lightbulb, label: "Tip" },
  good: { cls: "border-good/30 bg-good/[0.07]", icon: ShieldCheck, label: "Checked" },
};

export default function Callout({
  tone = "info",
  title,
  children,
  className,
}: {
  tone?: Tone;
  title?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  const s = styles[tone];
  const Icon = s.icon;
  return (
    <div role="note" className={cn("flex gap-3 rounded-md border px-4 py-3 text-sm leading-6", s.cls, className)}>
      <Icon
        aria-hidden
        className={cn(
          "mt-0.5 h-4 w-4 shrink-0",
          tone === "warn" ? "text-warn" : tone === "good" ? "text-good" : tone === "tip" ? "text-accent" : "text-ink-3"
        )}
      />
      <div className="min-w-0 text-ink-2">
        <span className="sr-only">{s.label}: </span>
        {title && <p className="font-semibold text-ink">{title}</p>}
        {children}
      </div>
    </div>
  );
}
