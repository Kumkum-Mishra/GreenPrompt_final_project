"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { cn } from "@/utils/cn";

export default function CopyButton({ text, label = "Copy", className }: { text: string; label?: string; className?: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 1600);
        } catch {
          /* clipboard blocked: ignore */
        }
      }}
      className={cn(
        "inline-flex h-7 items-center gap-1.5 rounded border border-line bg-surface px-2 text-xs font-medium text-ink-2 hover:bg-surface-2 hover:text-ink",
        className
      )}
    >
      {copied ? <Check aria-hidden className="h-3.5 w-3.5 text-good" /> : <Copy aria-hidden className="h-3.5 w-3.5" />}
      <span aria-live="polite">{copied ? "Copied" : label}</span>
    </button>
  );
}
