"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Download, Link2, Loader2, RotateCcw, Wand2 } from "lucide-react";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import Callout from "@/components/ui/Callout";
import { NumberField, Select, Slider } from "@/components/ui/Controls";
import Panel from "@/components/ui/Panel";
import { DEFAULT_GRID, roughTokens } from "@/lib/energy";
import { int, joules, pct, pp, signedPct } from "@/lib/format";
import { models } from "@/lib/registry";
import { analyzePrompt, ApiError } from "@/services/api";
import type { AnalyzeResponse, Lever, Profile } from "@/types/api";
import type { TaskId } from "@/types/research";
import { cn } from "@/utils/cn";
import EstimatePanel from "./EstimatePanel";
import { EXAMPLES, PROFILE_OPTIONS } from "./examples";
import LeverList from "./LeverList";
import PromptModelsChart from "./PromptModelsChart";
import TrimView from "./TrimView";

const MODEL_OPTIONS = [
  { value: "auto", label: "Recommended" },
  ...[...models]
    .sort((a, b) => a.active_params_b - b.active_params_b)
    .map((m) => ({ value: m.id, label: `${m.label}${m.moe ? " (MoE)" : ""}`, group: "Measured models" })),
];

export default function Optimizer() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const [prompt, setPrompt] = useState(params.get("p") ?? "");
  const [model, setModel] = useState(params.get("m") ?? "auto");
  const [task, setTask] = useState<Profile | "auto">((params.get("t") as Profile) ?? "auto");
  const [outOverride, setOutOverride] = useState<number | null>(params.get("o") ? Number(params.get("o")) : null);
  const [grid, setGrid] = useState(DEFAULT_GRID);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [applied, setApplied] = useState<string | null>(null);
  const reqId = useRef(0);
  const textRef = useRef<HTMLTextAreaElement>(null);

  const run = useCallback(async () => {
    const text = prompt.trim();
    if (!text) {
      setResult(null);
      setError(null);
      return;
    }
    const id = ++reqId.current;
    setLoading(true);
    try {
      const r = await analyzePrompt({
        prompt: text,
        model: model === "auto" ? null : model,
        task: task === "auto" ? null : task,
        expected_output_tokens: outOverride ? Math.round(outOverride) : null,
        grid_g_per_kwh: grid > 0 ? grid : DEFAULT_GRID,
      });
      if (id === reqId.current) {
        setResult(r);
        setError(null);
      }
    } catch (e) {
      if (id === reqId.current) setError(e instanceof ApiError ? e.message : "Unexpected error.");
    } finally {
      if (id === reqId.current) setLoading(false);
    }
  }, [prompt, model, task, outOverride, grid]);

  // Debounced live analysis.
  useEffect(() => {
    const t = setTimeout(run, prompt.trim() ? 450 : 0);
    return () => clearTimeout(t);
  }, [run, prompt]);

  // Keep the URL shareable.
  useEffect(() => {
    const t = setTimeout(() => {
      const q = new URLSearchParams();
      if (prompt.trim()) q.set("p", prompt.slice(0, 3000));
      if (model !== "auto") q.set("m", model);
      if (task !== "auto") q.set("t", task);
      if (outOverride) q.set("o", String(Math.round(outOverride)));
      const s = q.toString();
      router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
    }, 600);
    return () => clearTimeout(t);
  }, [prompt, model, task, outOverride, router, pathname]);

  const applyOutputControl = (lv: Lever) => {
    setPrompt((p) => `${p.trim()}\n\n${lv.action}`);
    if (lv.new_output_tokens) setOutOverride(Math.round(lv.new_output_tokens));
    setApplied(`Instruction added. Expected answer set to about ${int(lv.new_output_tokens ?? 0)} tokens, as measured for this intervention.`);
  };

  const exportJson = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify({ prompt, settings: { model, task, outOverride, grid }, result }, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "greenprompt-analysis.json";
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const benchmark = (result?.task.benchmark ?? null) as TaskId | null;
  const liveTokens = useMemo(() => roughTokens(prompt), [prompt]);
  const sw = result?.switch;

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      {/* ---------------------------------------------------------- input */}
      <div className="space-y-5 lg:sticky lg:top-20 lg:self-start">
        <Panel
          title="Prompt"
          subtitle="Paste a prompt as you would send it. Analysis runs as you type."
          actions={
            <span className="num font-mono text-xs text-ink-3" aria-live="polite">
              {result ? `${int(result.prompt_tokens)} tokens` : `≈ ${int(liveTokens)} tokens`}
            </span>
          }
          bodyClassName="p-0"
        >
          <label htmlFor="prompt" className="sr-only">
            Prompt
          </label>
          <textarea
            id="prompt"
            ref={textRef}
            value={prompt}
            onChange={(e) => {
              setPrompt(e.target.value);
              setApplied(null);
            }}
            onKeyDown={(e) => {
              if ((e.metaKey || e.ctrlKey) && e.key === "Enter") run();
            }}
            rows={9}
            maxLength={10000}
            placeholder="e.g. A bakery sells 24 muffins in the morning and three times as many in the afternoon…"
            className="block min-h-[8rem] sm:min-h-[13rem] w-full resize-y border-0 bg-transparent px-5 py-4 font-mono text-[0.85rem] leading-6 text-ink placeholder:text-ink-3 focus:outline-none"
          />
          <div className="flex flex-wrap items-center gap-1.5 border-t border-line px-4 py-3">
            <span className="mr-1 text-2xs font-semibold uppercase tracking-wider text-ink-3">Try</span>
            {EXAMPLES.map((ex) => (
              <button
                key={ex.label}
                type="button"
                onClick={() => {
                  setPrompt(ex.prompt);
                  setOutOverride(null);
                  setTask("auto");
                  setApplied(null);
                }}
                className="rounded border border-line bg-surface-2 px-2 py-1 text-xs text-ink-2 hover:border-line-strong hover:text-ink"
              >
                {ex.label}
              </button>
            ))}
          </div>
        </Panel>

        <Panel title="Settings" bodyClassName="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label="Model" value={model} onChange={setModel} options={MODEL_OPTIONS} />
            <Select label="Task" value={task} onChange={(v) => setTask(v as Profile | "auto")} options={PROFILE_OPTIONS} />
          </div>
          <div>
            <label className="flex items-center gap-2 text-[0.8rem] font-medium text-ink-2">
              <input
                type="checkbox"
                checked={outOverride !== null}
                onChange={(e) => setOutOverride(e.target.checked ? Math.round(result?.expected_output_tokens ?? 200) : null)}
                className="h-3.5 w-3.5 accent-[rgb(var(--accent))]"
              />
              Set the answer length myself
            </label>
            {outOverride !== null && (
              <Slider className="mt-3" label="Expected answer" value={outOverride} min={8} max={1024} onChange={setOutOverride} format={(v) => `${v} tokens`} />
            )}
          </div>
          <NumberField label="Grid carbon intensity (for CO₂e only)" value={grid} onChange={setGrid} min={1} max={2000} suffix="g CO₂e / kWh" />
          <div className="flex flex-wrap gap-2 pt-1">
            <Button variant="secondary" size="sm" onClick={run} disabled={!prompt.trim()}>
              <Wand2 aria-hidden className="h-3.5 w-3.5" /> Analyse now
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setPrompt("");
                setModel("auto");
                setTask("auto");
                setOutOverride(null);
                setApplied(null);
                textRef.current?.focus();
              }}
            >
              <RotateCcw aria-hidden className="h-3.5 w-3.5" /> Reset
            </Button>
            {result && (
              <>
                <Button variant="ghost" size="sm" onClick={() => navigator.clipboard?.writeText(window.location.href)}>
                  <Link2 aria-hidden className="h-3.5 w-3.5" /> Copy link
                </Button>
                <Button variant="ghost" size="sm" onClick={exportJson}>
                  <Download aria-hidden className="h-3.5 w-3.5" /> Export JSON
                </Button>
              </>
            )}
          </div>
        </Panel>
      </div>

      {/* -------------------------------------------------------- results */}
      <div className="min-w-0 space-y-5" aria-busy={loading}>
        <div className="flex min-h-[1.5rem] flex-wrap items-center gap-2 text-xs text-ink-3">
          {loading && (
            <span className="inline-flex items-center gap-1.5">
              <Loader2 aria-hidden className="h-3.5 w-3.5 animate-spin" /> Analysing…
            </span>
          )}
          {result && !loading && (
            <>
              <span>Task:</span>
              <Badge tone={result.task.profile === "image" || result.task.profile === "open" ? "warn" : "accent"}>{result.task.label}</Badge>
              <span>
                {result.task.benchmark ? `closest measured benchmark: ${result.task.benchmark.toUpperCase()}` : "no measured benchmark"} · confidence {result.task.confidence}
              </span>
            </>
          )}
        </div>

        {error && (
          <Callout tone="warn" title="The analysis service is not reachable">
            <p>{error}</p>
            <p className="mt-1">The Models, Mathematics and Datasets pages work without it.</p>
          </Callout>
        )}

        {!result && !error && <EmptyState />}

        {applied && <Callout tone="tip">{applied}</Callout>}

        {result && result.estimate === null && (
          <Callout tone="warn" title="No estimate for this kind of task">
            {result.message} Text models are listed on the Models page; for images, measure the generator on your own hardware.
          </Callout>
        )}

        {result?.estimate && result.model && (
          <>
            <EstimatePanel r={result} />

            {sw && (
              <div className="panel flex flex-wrap items-center justify-between gap-4 px-5 py-4">
                <p className="text-sm leading-6 text-ink-2">
                  For this task, <span className="font-semibold text-ink">{sw.to_label}</span> uses{" "}
                  <span className={cn("font-semibold", sw.energy_per_correct_change_pct < 0 ? "text-good" : "text-bad")}>
                    {signedPct(sw.energy_per_correct_change_pct)}
                  </span>{" "}
                  energy per correct answer with {pp(sw.accuracy_change_pp, 1)} accuracy.
                </p>
                <Button size="sm" variant="secondary" onClick={() => setModel(sw.to)}>
                  Use {sw.to_label}
                </Button>
              </div>
            )}

            <LeverList
              levers={result.levers}
              totalJ={result.estimate.total_j}
              onApplyOutputControl={applyOutputControl}
              onUseTrim={() => setPrompt(result.trim.trimmed)}
            />

            <PromptModelsChart
              promptTokens={result.prompt_tokens}
              task={benchmark}
              fixedOutput={outOverride ?? result.task.requested_output_tokens}
              selected={result.model.id}
              onSelect={setModel}
            />

            <TrimView trim={result.trim} promptTokens={result.prompt_tokens} />

            <details className="panel group px-5 py-3.5 text-sm">
              <summary className="cursor-pointer select-none font-semibold text-ink">How this was worked out</summary>
              <div className="mt-3 space-y-3 text-[0.85rem] leading-6 text-ink-2">
                <p>
                  <span className="font-medium text-ink">Task detection.</span> {result.task.signals.length ? result.task.signals.join("; ") : "no specific signals"}.
                  Scores: {Object.entries(result.task.scores).filter(([, v]) => v > 0).map(([k, v]) => `${k} ${v}`).join(", ") || "none"}.
                </p>
                <p>
                  <span className="font-medium text-ink">Model advice.</span> {result.recommendation.reason} Recommended: {result.recommendation.recommended.label} (
                  {pct(result.recommendation.recommended.accuracy, 1)}, {joules(result.recommendation.recommended.energy_per_correct_j)} per correct answer).
                </p>
                <ul className="list-disc space-y-1 pl-5 text-ink-3">
                  {result.notes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              </div>
            </details>
          </>
        )}
      </div>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="panel p-8">
      <p className="eyebrow">How it works</p>
      <h2 className="mt-2 text-xl font-semibold">Paste a prompt, or try an example on the left</h2>
      <ol className="mt-5 grid gap-5 sm:grid-cols-2">
        {[
          ["Detect the task", "Maths, knowledge, reading or code map to a measured benchmark; open writing and images are flagged as not measured."],
          ["Estimate the energy", "From the model's measured cost per input and output token, and its measured answer length for that task."],
          ["Rank what saves energy", "Shorter answers first; compression only above its break-even length; neural rewriting never."],
          ["Advise on the model", "The cheapest model per correct answer that stays within 5 pp of the most accurate."],
        ].map(([t, d], i) => (
          <li key={t} className="flex gap-3">
            <span className="num mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-line-strong font-mono text-xs text-ink-2">{i + 1}</span>
            <div>
              <p className="text-sm font-semibold text-ink">{t}</p>
              <p className="mt-0.5 text-[0.85rem] leading-6 text-ink-2">{d}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
