"use client";

import { useId, useState, type ReactNode } from "react";
import { Info } from "lucide-react";
import { cn } from "@/utils/cn";

/** Keyboard-accessible tooltip for short clarifications. */
export default function Tooltip({ label, className, children }: { label: string; className?: string; children?: ReactNode }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <span className="relative inline-flex">
      <button
        type="button"
        aria-describedby={open ? id : undefined}
        aria-label={children ? undefined : label}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
        className={cn("inline-flex items-center text-ink-3 hover:text-ink", className)}
      >
        {children ?? <Info aria-hidden className="h-3.5 w-3.5" />}
      </button>
      {open && (
        <span
          id={id}
          role="tooltip"
          className="absolute bottom-full left-1/2 z-30 mb-2 w-60 -translate-x-1/2 rounded-md bg-ink px-3 py-2 text-xs font-normal normal-case leading-snug tracking-normal text-bg shadow-pop"
        >
          {label}
        </span>
      )}
    </span>
  );
}
