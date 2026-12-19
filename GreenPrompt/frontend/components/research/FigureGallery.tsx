"use client";

import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import type { FigureEntry } from "@/types/research";

export default function FigureGallery({ figures }: { figures: FigureEntry[] }) {
  const [open, setOpen] = useState<FigureEntry | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const triggerRef = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (!open) return;
    triggerRef.current = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(null);
      // The close button is the only control in the dialog: keep focus on it.
      if (e.key === "Tab") {
        e.preventDefault();
        closeRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = prevOverflow;
      triggerRef.current?.focus();
    };
  }, [open]);
  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {figures.map((f, i) => (
          <figure key={f.src} className="panel group overflow-hidden">
            <button type="button" onClick={() => setOpen(f)} className="block w-full bg-white p-3" aria-label={`Enlarge figure: ${f.title}`}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={f.src} alt={`${f.title}. ${f.caption}`} loading="lazy" className="mx-auto h-48 w-full object-contain transition-transform duration-200 group-hover:scale-[1.02]" />
            </button>
            <figcaption className="border-t border-line px-4 py-3">
              <p className="text-2xs font-semibold uppercase tracking-wider text-ink-3">Figure {i + 1}</p>
              <p className="mt-0.5 text-sm font-semibold text-ink">{f.title}</p>
              <p className="mt-0.5 text-[0.8rem] leading-5 text-ink-3">{f.caption}</p>
            </figcaption>
          </figure>
        ))}
      </div>
      {open && (
        <div role="dialog" aria-modal="true" aria-label={open.title} className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" onClick={() => setOpen(null)}>
          <div className="relative max-h-full max-w-5xl overflow-auto rounded-lg bg-white p-4 shadow-pop" onClick={(e) => e.stopPropagation()}>
            <button ref={closeRef} type="button" onClick={() => setOpen(null)} aria-label="Close" className="absolute right-3 top-3 rounded-md bg-white/90 p-1.5 text-neutral-600 hover:text-black">
              <X className="h-4 w-4" />
            </button>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={open.src} alt={open.title} className="max-h-[80vh] w-auto" />
            <p className="mt-3 text-sm text-neutral-700">
              <span className="font-semibold">{open.title}.</span> {open.caption}
            </p>
          </div>
        </div>
      )}
    </>
  );
}
