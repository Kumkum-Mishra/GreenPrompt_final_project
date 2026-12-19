/** Word-level diff (LCS) for showing what the safe trim removed. */
export type DiffPart = { type: "same" | "removed" | "added"; text: string };

const split = (s: string) => s.split(/(\s+)/).filter((t) => t.length > 0);

export function wordDiff(a: string, b: string, limit = 2500): DiffPart[] {
  const x = split(a);
  const y = split(b);
  if (x.length * y.length > limit * limit) {
    return [
      { type: "removed", text: a },
      { type: "added", text: b },
    ];
  }
  const n = x.length;
  const m = y.length;
  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      dp[i][j] = x[i] === y[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }
  const out: DiffPart[] = [];
  const push = (type: DiffPart["type"], text: string) => {
    const last = out[out.length - 1];
    if (last && last.type === type) last.text += text;
    else out.push({ type, text });
  };
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (x[i] === y[j]) {
      push("same", x[i]);
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      push("removed", x[i++]);
    } else {
      push("added", y[j++]);
    }
  }
  while (i < n) push("removed", x[i++]);
  while (j < m) push("added", y[j++]);
  return out;
}
