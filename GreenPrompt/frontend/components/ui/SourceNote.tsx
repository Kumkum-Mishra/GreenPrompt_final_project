import Link from "next/link";
import { cn } from "@/utils/cn";

/** "Source: Paper 2, Table 4 · dataset" line under a figure or number. */
export default function SourceNote({
  children,
  dataset,
  className,
}: {
  children: React.ReactNode;
  dataset?: string;
  className?: string;
}) {
  return (
    <p className={cn("text-2xs leading-4 text-ink-3", className)}>
      <span className="font-semibold uppercase tracking-wider">Source</span> · {children}
      {dataset && (
        <>
          {" · "}
          <Link href={`/datasets#${dataset}`} className="link">
            data
          </Link>
        </>
      )}
    </p>
  );
}
