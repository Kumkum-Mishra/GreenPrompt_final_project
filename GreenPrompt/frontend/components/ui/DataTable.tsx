"use client";

import { useMemo, useState, type ReactNode } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { cn } from "@/utils/cn";

export interface Column<T> {
  key: string;
  header: ReactNode;
  /** Value used for sorting; omit to make the column unsortable. */
  sortValue?: (row: T) => number | string;
  render: (row: T) => ReactNode;
  numeric?: boolean;
  className?: string;
  title?: string;
}

export default function DataTable<T>({
  columns,
  rows,
  rowKey,
  caption,
  initialSort,
  highlight,
  dense = false,
  className,
}: {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  caption?: ReactNode;
  initialSort?: { key: string; dir: "asc" | "desc" };
  highlight?: (row: T) => boolean;
  dense?: boolean;
  className?: string;
}) {
  const [sort, setSort] = useState(initialSort);
  const sorted = useMemo(() => {
    if (!sort) return rows;
    const col = columns.find((c) => c.key === sort.key);
    if (!col?.sortValue) return rows;
    const sv = col.sortValue;
    return [...rows].sort((a, b) => {
      const x = sv(a);
      const y = sv(b);
      const cmp = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y));
      return sort.dir === "asc" ? cmp : -cmp;
    });
  }, [rows, columns, sort]);

  const toggle = (key: string) =>
    setSort((s) => (s?.key === key ? { key, dir: s.dir === "asc" ? "desc" : "asc" } : { key, dir: "asc" }));

  return (
    <div className={cn("overflow-x-auto", className)}>
      <table className="w-full border-collapse text-sm">
        {caption && <caption className="pb-2 text-left text-[0.8rem] text-ink-3">{caption}</caption>}
        <thead>
          <tr className="border-b border-line-strong">
            {columns.map((c) => {
              const active = sort?.key === c.key;
              const Icon = active ? (sort?.dir === "asc" ? ArrowUp : ArrowDown) : ArrowUpDown;
              return (
                <th
                  key={c.key}
                  scope="col"
                  title={c.title}
                  aria-sort={active ? (sort?.dir === "asc" ? "ascending" : "descending") : undefined}
                  className={cn(
                    "whitespace-nowrap px-3 py-2 text-2xs font-semibold uppercase tracking-wider text-ink-3",
                    c.numeric ? "text-right" : "text-left",
                    c.className
                  )}
                >
                  {c.sortValue ? (
                    <button
                      type="button"
                      onClick={() => toggle(c.key)}
                      className={cn("inline-flex items-center gap-1 hover:text-ink", active && "text-ink")}
                    >
                      {c.header}
                      <Icon aria-hidden className="h-3 w-3 opacity-60" />
                    </button>
                  ) : (
                    c.header
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sorted.map((row) => (
            <tr
              key={rowKey(row)}
              className={cn(
                "border-b border-line/70 transition-colors hover:bg-surface-2/70",
                highlight?.(row) && "bg-accent-soft/50 hover:bg-accent-soft/70"
              )}
            >
              {columns.map((c) => (
                <td
                  key={c.key}
                  className={cn(
                    "px-3 text-ink-2",
                    dense ? "py-1.5" : "py-2.5",
                    c.numeric && "num text-right",
                    c.className
                  )}
                >
                  {c.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
