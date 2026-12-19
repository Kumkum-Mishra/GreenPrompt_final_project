/** Energy accounting from Paper 1 and Paper 2 (mirror of backend/research/energy.py). */
import type { Coefficients, ModelEntry, TaskKey } from "@/types/research";

type Coef = Pick<Coefficients, "e0" | "c_p" | "c_d" | "c_x">;

export interface Breakdown {
  total: number;
  low: number;
  high: number;
  fixed: number;
  input: number;
  output: number;
  interaction: number;
}

const raw = (c: Coef, i: 0 | 1 | 2, tIn: number, tOut: number) =>
  c.e0[i] + c.c_p[i] * tIn + c.c_d[i] * tOut + c.c_x[i] * tIn * tOut;

/** E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out, floored at 0 J. */
export function requestEnergy(c: Coef, tIn: number, tOut: number): Breakdown {
  const total = raw(c, 0, tIn, tOut);
  const a = raw(c, 1, tIn, tOut);
  const b = raw(c, 2, tIn, tOut);
  return {
    total: Math.max(total, 0),
    low: Math.max(Math.min(a, b, total), 0),
    high: Math.max(a, b, total, 0),
    fixed: c.e0[0],
    input: c.c_p[0] * tIn,
    output: c.c_d[0] * tOut,
    interaction: c.c_x[0] * tIn * tOut,
  };
}

export const energyPerCorrect = (eRequest: number, accuracy: number) =>
  accuracy > 0 ? eRequest / accuracy : Infinity;

/** L* = (a + c_d·ΔT_out) / (c_p·r − b); Infinity when c_p·r ≤ b (never pays). */
export function breakEven(a: number, b: number, cP: number, r: number, cD = 0, dOut = 0): number {
  const margin = cP * r - b;
  if (margin <= 0) return Infinity;
  return Math.max((a + cD * dOut) / margin, 0);
}

export const netCompressionSaving = (L: number, a: number, b: number, cP: number, r: number, cD = 0, dOut = 0) =>
  cP * r * L - (a + b * L) - cD * dOut;

/** R = c_d·ΔT_out / (c_p·|ΔT_in|). R > 1: longer answers cancel the input saving. */
export const rebound = (cD: number, dOut: number, cP: number, dIn: number) =>
  dIn === 0 ? (dOut > 0 ? Infinity : 0) : (cD * dOut) / (cP * Math.abs(dIn));

/** q* = 1 − (E_s1 + E_s2)/E_L. A cascade saves energy only if q < q*. */
export const qStar = (eS1: number, eS2: number, eL: number) => 1 - (eS1 + eS2) / eL;

export const cascadeEnergy = (eS1: number, eS2: number, eL: number, q: number) => eS1 + eS2 + q * eL;

export const toWh = (j: number) => j / 3600;
export const toGramsCO2e = (j: number, gridGPerKWh: number) => (j / 3.6e6) * gridGPerKWh;

/** Expected answer length: measured mean for the task, pooled otherwise. */
export const expectedOutput = (m: ModelEntry, task: TaskKey) => m.tasks[task].output_tokens_mean;

/** Rough token count for live typing (about 4 characters per token in English). */
export const roughTokens = (text: string) => (text.trim() ? Math.max(1, Math.round(text.trim().length / 4)) : 0);

export const DEFAULT_GRID = 480; // g CO2e per kWh, world average (Ember, Global Electricity Review 2024)
