import parity from "./fixtures/backend_parity.json";
import { headline, models, TASK_IDS } from "@/lib/registry";
import { pareto, smallestAdequate } from "@/lib/select";
import type { TaskKey } from "@/types/research";

const rows = (task: TaskKey) => models.map((m) => ({ id: m.id, accuracy: m.tasks[task].accuracy, ec: m.tasks[task].energy_per_correct_j }));

describe("smallest-adequate recommender matches the backend", () => {
  it.each(["pooled", ...TASK_IDS] as TaskKey[])("%s", (task) => {
    const r = rows(task);
    const best = Math.max(...r.map((x) => x.accuracy));
    const expected = parity.recommend[task as keyof typeof parity.recommend];
    expect(best - 0.05).toBeCloseTo(expected.threshold, 9);
    expect(smallestAdequate(r, best - 0.05).id).toBe(expected.recommended);
    expect(Array.from(pareto(r)).sort()).toEqual(expected.pareto);
  });
});

describe("paper results the pages quote", () => {
  it("Paper 2 picks: qwen3:30b-a3b pooled, gemma4:26b on MBPP", () => {
    const pick = (t: TaskKey) => {
      const r = rows(t);
      return smallestAdequate(r, Math.max(...r.map((x) => x.accuracy)) - 0.05).id;
    };
    expect(pick("pooled")).toBe("qwen3:30b-a3b-instruct-2507-q4_K_M");
    expect(pick("mbpp")).toBe("gemma4:26b");
  });

  it("headline numbers", () => {
    const h = headline();
    expect(h.nModels).toBe(14);
    expect(h.items).toBe(800);
    expect(Math.round(h.ratioMin)).toBe(22);
    expect(Math.round(h.ratioMax)).toBe(41);
    expect(h.spread).toBeCloseTo(7.4, 1);
    expect(h.catalogueTau).toBeCloseTo(0.21, 2);
  });
});

describe("pareto and smallestAdequate", () => {
  const r = [
    { id: "a", accuracy: 0.9, ec: 300 },
    { id: "b", accuracy: 0.85, ec: 100 },
    { id: "c", accuracy: 0.8, ec: 200 }, // dominated by b
    { id: "d", accuracy: 0.7, ec: 50 },
  ];

  it("excludes dominated models", () => {
    expect(Array.from(pareto(r)).sort()).toEqual(["a", "b", "d"]);
  });

  it("picks the cheapest model above the bar", () => {
    expect(smallestAdequate(r, 0.84).id).toBe("b");
    expect(smallestAdequate(r, 0.88).id).toBe("a");
  });

  it("falls back to the most accurate model when none clears the bar", () => {
    expect(smallestAdequate(r, 0.95).id).toBe("a");
  });
});
