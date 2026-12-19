import katex from "katex";
import { cn } from "@/utils/cn";

/** Server-rendered KaTeX: no client JavaScript, works without network. */
export default function Equation({
  tex,
  display = true,
  className,
  label,
}: {
  tex: string;
  display?: boolean;
  className?: string;
  label?: string;
}) {
  const html = katex.renderToString(tex, { displayMode: display, throwOnError: false, output: "htmlAndMathml" });
  if (!display) {
    return <span className={className} dangerouslySetInnerHTML={{ __html: html }} />;
  }
  return (
    <div className={cn("flex items-center gap-4", className)}>
      <div className="min-w-0 flex-1" dangerouslySetInnerHTML={{ __html: html }} />
      {label && <span className="shrink-0 font-mono text-xs text-ink-3">({label})</span>}
    </div>
  );
}

export function Tex({ children }: { children: string }) {
  return <Equation tex={children} display={false} />;
}
