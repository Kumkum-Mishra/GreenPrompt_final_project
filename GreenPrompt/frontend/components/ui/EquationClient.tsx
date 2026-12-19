"use client";

import katex from "katex";
import { useMemo } from "react";

/** Inline KaTeX for client components (server pages use Equation). */
export function Tex({ children }: { children: string }) {
  const html = useMemo(() => katex.renderToString(children, { throwOnError: false, output: "htmlAndMathml" }), [children]);
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

export function TexBlock({ children }: { children: string }) {
  const html = useMemo(
    () => katex.renderToString(children, { displayMode: true, throwOnError: false, output: "htmlAndMathml" }),
    [children]
  );
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}
