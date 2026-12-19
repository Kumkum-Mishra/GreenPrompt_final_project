"use client";

import { useState, type ReactNode } from "react";
import { BarChart3, Table2 } from "lucide-react";
import { cn } from "@/utils/cn";

export type Swatch = "dense" | "moe" | "series-3" | "series-4" | "accent" | "ink-3";
export type Mark = "circle" | "triangle" | "square" | "line" | "dash";

export interface LegendItem {
  label: string;
  swatch: Swatch;
  mark?: Mark;
}

const fillClass: Record<Swatch, string> = {
  dense: "fill-dense stroke-dense",
  moe: "fill-moe stroke-moe",
  "series-3": "fill-series-3 stroke-series-3",
  "series-4": "fill-series-4 stroke-series-4",
  accent: "fill-accent stroke-accent",
  "ink-3": "fill-ink-3 stroke-ink-3",
};

export function MarkIcon({ swatch, mark = "circle", size = 10 }: { swatch: Swatch; mark?: Mark; size?: number }) {
  const c = fillClass[swatch];
  return (
    <svg width={size + 4} height={size + 4} viewBox="0 0 14 14" aria-hidden className="shrink-0">
      {mark === "circle" && <circle cx="7" cy="7" r="5" className={c} />}
      {mark === "triangle" && <path d="M7 1.5 L12.5 12 L1.5 12 Z" className={c} />}
      {mark === "square" && <rect x="2" y="2" width="10" height="10" rx="2" className={c} />}
      {mark === "line" && <line x1="1" y1="7" x2="13" y2="7" strokeWidth="2" className={c} />}
      {mark === "dash" && <line x1="1" y1="7" x2="13" y2="7" strokeWidth="2" strokeDasharray="3 2" className={c} />}
    </svg>
  );
}

export function Legend({ items, className }: { items: LegendItem[]; className?: string }) {
  return (
    <ul className={cn("flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-2", className)}>
      {items.map((i) => (
        <li key={i.label} className="inline-flex items-center gap-1.5">
          <MarkIcon swatch={i.swatch} mark={i.mark} />
          {i.label}
        </li>
      ))}
    </ul>
  );
}

/** Figure wrapper: title, legend, chart/table toggle (table = accessible view), source line. */
export default function ChartFrame({
  title,
  subtitle,
  legend,
  table,
  source,
  children,
  className,
  controls,
  height = 340,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  legend?: LegendItem[];
  table?: ReactNode;
  source?: ReactNode;
  children: ReactNode;
  className?: string;
  controls?: ReactNode;
  height?: number;
}) {
  const [view, setView] = useState<"chart" | "table">("chart");
  return (
    <figure className={cn("panel overflow-hidden", className)}>
      <div className="flex flex-wrap items-start justify-between gap-3 px-5 pt-4">
        <div className="min-w-0 max-w-2xl">
          <figcaption className="text-[0.95rem] font-semibold text-ink">{title}</figcaption>
          {subtitle && <p className="mt-0.5 text-[0.8rem] leading-5 text-ink-3">{subtitle}</p>}
        </div>
        <div className="flex items-center gap-2">
          {controls}
          {table && (
            <button
              type="button"
              onClick={() => setView((v) => (v === "chart" ? "table" : "chart"))}
              className="inline-flex h-7 items-center gap-1.5 rounded border border-line px-2 text-xs font-medium text-ink-2 hover:bg-surface-2 hover:text-ink"
              aria-pressed={view === "table"}
            >
              {view === "chart" ? <Table2 aria-hidden className="h-3.5 w-3.5" /> : <BarChart3 aria-hidden className="h-3.5 w-3.5" />}
              {view === "chart" ? "Table" : "Chart"}
            </button>
          )}
        </div>
      </div>
      {legend && view === "chart" && <Legend items={legend} className="px-5 pt-3" />}
      <div className="px-3 pb-2 pt-3">
        {view === "chart" ? (
          <div style={{ height }} className="w-full">
            {children}
          </div>
        ) : (
          <div className="max-h-[420px] overflow-auto px-2">{table}</div>
        )}
      </div>
      {source && <div className="border-t border-line px-5 py-2.5">{source}</div>}
    </figure>
  );
}

export const chartFill = fillClass;
