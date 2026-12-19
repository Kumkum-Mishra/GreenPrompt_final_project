import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

export type Tone = "neutral" | "accent" | "good" | "warn" | "bad" | "dense" | "moe";

const tones: Record<Tone, string> = {
  neutral: "border-line bg-surface-2 text-ink-2",
  accent: "border-accent/25 bg-accent-soft text-accent-strong dark:text-accent",
  good: "border-good/25 bg-good/10 text-good",
  warn: "border-warn/30 bg-warn/10 text-warn",
  bad: "border-bad/25 bg-bad/10 text-bad",
  dense: "border-dense/30 bg-dense/10 text-dense",
  moe: "border-moe/30 bg-moe/10 text-[rgb(196_80_20)] dark:text-moe",
};

export default function Badge({
  tone = "neutral",
  icon,
  children,
  className,
}: {
  tone?: Tone;
  icon?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded border px-1.5 py-0.5 text-2xs font-medium leading-4",
        tones[tone],
        className
      )}
    >
      {icon}
      {children}
    </span>
  );
}
