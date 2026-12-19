import { wordDiff } from "@/lib/diff";
import { bytes, grams, joules, pct, pp, share, sig, signedPct, wattHours } from "@/lib/format";

describe("format", () => {
  it("sig rounds to significant figures", () => {
    expect(sig(0.0227)).toBe("0.0227");
    expect(sig(123.456)).toBe("123");
    expect(sig(Infinity)).toBe("∞");
    expect(sig(0)).toBe("0");
  });

  it("joules picks a sensible unit and precision", () => {
    expect(joules(204.4)).toBe("204 J");
    expect(joules(58.34)).toBe("58.3 J");
    expect(joules(0.812)).toBe("0.81 J");
    expect(joules(12500)).toBe("12.5 kJ");
    expect(joules(Infinity)).toBe("∞");
  });

  it("watt-hours and grams scale their units", () => {
    expect(wattHours(117)).toBe("32.5 mWh");
    expect(wattHours(7200)).toBe("2 Wh");
    expect(grams(0.0272)).toBe("27.2 mg CO₂e");
    expect(grams(1500)).toBe("1.5 kg CO₂e");
  });

  it("share never rounds to a misleading 0% or 100%", () => {
    expect(share(0.9972)).toBe("99.7%");
    expect(share(0.99996)).toBe(">99.9%");
    expect(share(1)).toBe("100%");
    expect(share(0.0001)).toBe("<0.1%");
    expect(share(0.004)).toBe("0.4%");
    expect(share(0.42)).toBe("42%");
    expect(share(0)).toBe("0%");
  });

  it("signed values use a true minus sign", () => {
    expect(signedPct(-12)).toBe("−12%");
    expect(signedPct(5)).toBe("+5%");
    expect(pp(-3)).toMatch(/^−3/);
    expect(pct(0.125, 1)).toBe("12.5%");
  });

  it("bytes", () => {
    expect(bytes(2048)).toMatch(/2 KB/);
  });
});

describe("wordDiff", () => {
  const text = (parts: ReturnType<typeof wordDiff>, type: string) => parts.filter((p) => p.type === type).map((p) => p.text).join("");

  it("marks removed words and keeps the rest", () => {
    const d = wordDiff("Could you please tell me the speed?", "Tell me the speed.");
    expect(text(d, "same")).toContain("me the");
    expect(text(d, "removed")).toContain("please");
  });

  it("identical strings are one unchanged part", () => {
    expect(wordDiff("a b c", "a b c")).toEqual([{ type: "same", text: "a b c" }]);
  });

  it("falls back to replace-all for very long inputs", () => {
    const d = wordDiff("x ".repeat(50), "y ".repeat(50), 10);
    expect(d.map((p) => p.type)).toEqual(["removed", "added"]);
  });
});
