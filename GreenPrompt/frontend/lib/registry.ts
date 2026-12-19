import raw from "@/data/research/registry.json";
import type { ModelEntry, Registry, TaskId, TaskKey } from "@/types/research";

export const registry = raw as unknown as Registry;

export const TASK_IDS: TaskId[] = ["gsm8k", "mmlu", "squad", "mbpp"];

export const models: ModelEntry[] = registry.models;

export function getModel(id: string): ModelEntry {
  const m = models.find((x) => x.id === id || x.label === id);
  if (!m) throw new Error(`Unknown model ${id}`);
  return m;
}

export function taskLabel(task: TaskKey): string {
  if (task === "pooled") return "All four tasks";
  return registry.tasks[task].label;
}

export function benchmarkLabel(task: TaskKey): string {
  if (task === "pooled") return "Pooled";
  return registry.tasks[task].benchmark;
}

/** Headline numbers computed from the data, never typed in by hand. */
export function headline() {
  const pooled = models.map((m) => m.tasks.pooled);
  const ec = pooled.map((t) => t.energy_per_correct_j);
  const acc = pooled.map((t) => t.accuracy);
  const ratios = models.map((m) => m.coefficients.cd_over_cp);
  const h1 = registry.paper2.hypotheses.find((h) => h.id === "H1");
  const tau = h1 ? Number(/tau = ([0-9.]+)/.exec(h1.statistic)?.[1]) : NaN;
  const oracle = registry.paper2.policies.find((p) => p.policy === "oracle");
  return {
    ratioMin: Math.min(...ratios),
    ratioMax: Math.max(...ratios),
    spread: Math.max(...ec) / Math.min(...ec),
    accMin: Math.min(...acc),
    accMax: Math.max(...acc),
    catalogueTau: tau,
    oracleSaving: oracle ? oracle.saving_vs_large : NaN,
    oracleAccGain: oracle ? oracle.d_acc_pp : NaN,
    items: registry.paper2.summary.items,
    nModels: models.length,
  };
}

export const MODEL_ORDER = [...models].sort((a, b) => a.active_params_b - b.active_params_b).map((m) => m.id);
