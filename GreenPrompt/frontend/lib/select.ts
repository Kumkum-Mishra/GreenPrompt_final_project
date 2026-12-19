/** Selection helpers shared by the Models page and the Optimizer (mirror of backend recommender). */

export interface Candidate {
  id: string;
  accuracy: number;
  ec: number; // energy per correct answer
}

/** Ids of models that no other model beats on both accuracy and energy per correct answer. */
export function pareto(rows: Candidate[]): Set<string> {
  const front = new Set<string>();
  for (const r of rows) {
    const dominated = rows.some(
      (o) => o !== r && o.accuracy >= r.accuracy && o.ec <= r.ec && (o.accuracy > r.accuracy || o.ec < r.ec)
    );
    if (!dominated) front.add(r.id);
  }
  return front;
}

/** Lowest energy per correct answer among models at or above the threshold. */
export function smallestAdequate<T extends Candidate>(rows: T[], threshold: number): T {
  const ok = rows.filter((r) => r.accuracy >= threshold - 1e-9).sort((a, b) => a.ec - b.ec);
  return ok[0] ?? [...rows].sort((a, b) => b.accuracy - a.accuracy)[0];
}
