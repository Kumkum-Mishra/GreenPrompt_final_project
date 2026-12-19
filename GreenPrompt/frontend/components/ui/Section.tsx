import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

export function PageHeader({
  eyebrow,
  title,
  lede,
  children,
  className,
}: {
  eyebrow?: string;
  title: ReactNode;
  lede?: ReactNode;
  children?: ReactNode;
  className?: string;
}) {
  return (
    <header className={cn("border-b border-line bg-surface/60", className)}>
      <div className="container py-12 md:py-16">
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1 className="mt-3 max-w-3xl text-[2.25rem] font-semibold leading-[1.1] md:text-[2.9rem]">{title}</h1>
        {lede && <p className="mt-4 max-w-2xl text-[1.05rem] leading-7 text-ink-2">{lede}</p>}
        {children && <div className="mt-6">{children}</div>}
      </div>
    </header>
  );
}

export default function Section({
  id,
  eyebrow,
  title,
  lede,
  children,
  className,
  actions,
}: {
  id?: string;
  eyebrow?: string;
  title?: ReactNode;
  lede?: ReactNode;
  children: ReactNode;
  className?: string;
  actions?: ReactNode;
}) {
  return (
    <section id={id} className={cn("scroll-mt-24 py-12 md:py-14", className)}>
      {(title || eyebrow) && (
        <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
          <div className="max-w-2xl">
            {eyebrow && <p className="eyebrow">{eyebrow}</p>}
            {title && <h2 className="mt-2 text-[1.65rem] font-semibold leading-tight">{title}</h2>}
            {lede && <p className="mt-2 text-[0.95rem] leading-7 text-ink-2">{lede}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}
