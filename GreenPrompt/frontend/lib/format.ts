/** Number formatting: always with units, rounded to what the measurement supports. */

const nf = (digits: number) =>
  new Intl.NumberFormat("en-GB", { maximumFractionDigits: digits, minimumFractionDigits: 0 });

export function sig(value: number, digits = 3): string {
  if (!Number.isFinite(value)) return value > 0 ? "∞" : "−∞";
  if (value === 0) return "0";
  const abs = Math.abs(value);
  const decimals = Math.max(0, digits - Math.floor(Math.log10(abs)) - 1);
  return nf(Math.min(decimals, 6)).format(value);
}

export function joules(j: number): string {
  if (!Number.isFinite(j)) return "∞";
  const abs = Math.abs(j);
  if (abs >= 1e6) return `${sig(j / 1e6)} MJ`;
  if (abs >= 1e4) return `${sig(j / 1e3)} kJ`;
  if (abs >= 100) return `${nf(0).format(j)} J`;
  if (abs >= 10) return `${nf(1).format(j)} J`;
  return `${sig(j, 2)} J`;
}

export function wattHours(j: number): string {
  const wh = j / 3600;
  if (wh >= 1000) return `${sig(wh / 1000)} kWh`;
  if (wh >= 1) return `${sig(wh)} Wh`;
  return `${sig(wh * 1000)} mWh`;
}

export function grams(g: number): string {
  if (g >= 1000) return `${sig(g / 1000)} kg CO₂e`;
  if (g >= 1) return `${sig(g)} g CO₂e`;
  return `${sig(g * 1000)} mg CO₂e`;
}

export function pct(fraction: number, digits = 0): string {
  return `${nf(digits).format(fraction * 100)}%`;
}

/** A share of a whole that never rounds to a misleading 0% or 100%. */
export function share(fraction: number): string {
  const p = fraction * 100;
  if (p <= 0) return "0%";
  if (p >= 100) return "100%";
  if (p >= 99.95) return ">99.9%";
  if (p < 0.05) return "<0.1%";
  return p >= 99 || p < 1 ? `${p.toFixed(1)}%` : `${Math.round(p)}%`;
}

export function signedPct(value: number, digits = 0): string {
  const s = nf(digits).format(Math.abs(value));
  return `${value > 0 ? "+" : value < 0 ? "−" : ""}${s}%`;
}

export function pp(value: number, digits = 0): string {
  const s = nf(digits).format(Math.abs(value));
  return `${value > 0 ? "+" : value < 0 ? "−" : "±"}${s} pp`;
}

export function tokens(n: number): string {
  return `${nf(0).format(Math.round(n))} token${Math.round(n) === 1 ? "" : "s"}`;
}

export function int(n: number): string {
  return nf(0).format(Math.round(n));
}

export function range(lo: number, hi: number, fmt: (x: number) => string = (x) => sig(x)): string {
  return `${fmt(lo)}–${fmt(hi)}`;
}

export function times(x: number, digits = 1): string {
  return `${nf(digits).format(x)}×`;
}

export function bytes(n: number): string {
  if (n >= 1 << 20) return `${sig(n / (1 << 20), 2)} MB`;
  if (n >= 1 << 10) return `${nf(0).format(n / (1 << 10))} KB`;
  return `${n} B`;
}

/** Display label of a model id (drops the long quantisation suffix). */
export const modelLabel = (id: string) => id.replace("-instruct-2507-q4_K_M", "");
