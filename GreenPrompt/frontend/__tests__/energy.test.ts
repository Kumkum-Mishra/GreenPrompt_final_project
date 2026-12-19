import parity from "./fixtures/backend_parity.json";
import { breakEven, cascadeEnergy, energyPerCorrect, netCompressionSaving, qStar, rebound, requestEnergy, roughTokens, toGramsCO2e, toWh } from "@/lib/energy";
import { getModel } from "@/lib/registry";

describe("requestEnergy matches the Python research core", () => {
  it.each(parity.energy.map((c) => [c.id, c.t_in, c.t_out, c] as const))("%s at %i in / %i out", (id, tIn, tOut, c) => {
    const e = requestEnergy(getModel(id).coefficients, tIn, tOut);
    expect(e.total).toBeCloseTo(c.total, 6);
    expect(e.low).toBeCloseTo(c.low, 6);
    expect(e.high).toBeCloseTo(c.high, 6);
    expect(e.output).toBeCloseTo(c.output, 6);
  });

  it("output-control saving equals the energy difference", () => {
    for (const c of parity.energy) {
      const m = getModel(c.id);
      const full = requestEnergy(m.coefficients, c.t_in, c.t_out);
      const half = requestEnergy(m.coefficients, c.t_in, c.t_out / 2);
      // Unfloored difference: compare the component sums, as the backend does.
      const diff = full.output + full.interaction - (half.output + half.interaction);
      expect(diff).toBeCloseTo(c.saving_half, 6);
    }
  });
});

describe("requestEnergy", () => {
  const coef = { e0: [-5, -8, -2], c_p: [0.02, 0.01, 0.03], c_d: [0.8, 0.7, 0.9], c_x: [0, 0, 0] } as never;

  it("floors totals at 0 J for tiny requests with a negative intercept", () => {
    const e = requestEnergy(coef, 0, 1);
    expect(e.total).toBe(0);
    expect(e.low).toBe(0);
  });

  it("keeps low ≤ total ≤ high", () => {
    const e = requestEnergy(coef, 500, 200);
    expect(e.low).toBeLessThanOrEqual(e.total);
    expect(e.total).toBeLessThanOrEqual(e.high);
  });
});

describe("compression break-even (Paper 1)", () => {
  it.each(parity.break_even.map((b) => [b.args.join(", "), b] as const))("L*(%s)", (_, b) => {
    const [a, bb, cP, r, cD = 0, dOut = 0] = b.args;
    const L = breakEven(a, bb, cP, r, cD, dOut);
    if (b.L === null) expect(L).toBe(Infinity);
    else expect(L).toBeCloseTo(b.L, 6);
  });

  it("net saving is zero at the break-even length", () => {
    const L = breakEven(5.88, 0.00973, 0.0227, 0.51);
    expect(netCompressionSaving(L, 5.88, 0.00973, 0.0227, 0.51)).toBeCloseTo(0, 9);
    expect(netCompressionSaving(L * 2, 5.88, 0.00973, 0.0227, 0.51)).toBeGreaterThan(0);
  });

  it("the fine-tuned rewriter never pays", () => {
    expect(breakEven(-7.18, 0.356, 0.0227, 0.04)).toBe(Infinity);
  });
});

describe("rebound, cascade and units", () => {
  it("rebound above 1 means longer answers cancel the input saving", () => {
    expect(rebound(0.78, 10, 0.0227, 200)).toBeCloseTo((0.78 * 10) / (0.0227 * 200), 9);
    expect(rebound(0.78, 0, 0.0227, 0)).toBe(0);
    expect(rebound(0.78, 5, 0.0227, 0)).toBe(Infinity);
  });

  it("a cascade breaks even at q*", () => {
    const q = qStar(20, 30, 200);
    expect(q).toBeCloseTo(0.75, 9);
    expect(cascadeEnergy(20, 30, 200, q)).toBeCloseTo(200, 9);
  });

  it("energy per correct answer and unit conversions", () => {
    expect(energyPerCorrect(100, 0.5)).toBe(200);
    expect(energyPerCorrect(100, 0)).toBe(Infinity);
    expect(toWh(3600)).toBe(1);
    expect(toGramsCO2e(3.6e6, 480)).toBeCloseTo(480, 9);
  });

  it("rough token count is about four characters per token", () => {
    expect(roughTokens("")).toBe(0);
    expect(roughTokens("   ")).toBe(0);
    expect(roughTokens("hi")).toBe(1);
    expect(roughTokens("a".repeat(400))).toBe(100);
  });
});
