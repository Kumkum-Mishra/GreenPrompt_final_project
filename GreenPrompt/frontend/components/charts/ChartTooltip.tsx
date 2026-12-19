import type { ReactNode } from "react";

/** Tooltip body shared by all charts (Recharts `content` prop). */
export function TooltipCard({ title, rows }: { title: ReactNode; rows: [ReactNode, ReactNode][] }) {
  return (
    <div className="pointer-events-none min-w-[11rem] rounded-md border border-line bg-surface px-3 py-2 text-xs shadow-pop">
      <p className="mb-1.5 font-semibold text-ink">{title}</p>
      <dl className="space-y-0.5">
        {rows.map(([k, v], i) => (
          <div key={i} className="flex justify-between gap-4">
            <dt className="text-ink-3">{k}</dt>
            <dd className="num font-medium text-ink">{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
