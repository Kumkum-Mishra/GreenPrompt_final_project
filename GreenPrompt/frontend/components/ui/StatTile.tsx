import Link from "next/link";
import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

export default function StatTile({
  value,
  unit,
  label,
  detail,
  href,
  source,
  className,
  emphasis = false,
}: {
  value: ReactNode;
  unit?: ReactNode;
  label: ReactNode;
  detail?: ReactNode;
  href?: string;
  source?: string;
  className?: string;
  emphasis?: boolean;
}) {
  const body = (
    <>
      <div className="flex items-baseline gap-1.5">
        <span className={cn("font-serif font-semibold leading-none text-ink", emphasis ? "text-5xl" : "text-[2.4rem]")}>
          {value}
        </span>
        {unit && <span className="text-sm font-medium text-ink-3">{unit}</span>}
      </div>
      <p className="mt-3 text-sm font-medium leading-5 text-ink">{label}</p>
      {detail && <p className="mt-1 text-[0.8rem] leading-5 text-ink-3">{detail}</p>}
      {source && (
        <p className="mt-3 text-2xs font-medium uppercase tracking-wider text-ink-3 group-hover:text-accent">
          {source} {href && "→"}
        </p>
      )}
    </>
  );
  const cls = cn("group block border-l-2 border-line py-1 pl-4 transition-colors", href && "hover:border-accent", className);
  return href ? (
    <Link href={href} className={cls}>
      {body}
    </Link>
  ) : (
    <div className={cls}>{body}</div>
  );
}
