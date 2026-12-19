"""E3 step 6: effect of the rule guard, computed from the saved per-item evaluation (no regeneration).

Guard (fixed before this analysis, same rules the teacher pairs had to pass):
  accept the rewrite only if Llama-3.2 tokens(out) < tokens(in) AND every number is kept AND every code span,
  URL and double-quoted string is kept; otherwise send the original prompt unchanged.
The guard is a regex plus a token count on the CPU; its energy is negligible next to the rewriter itself.

Reports, per model x decoding x tier: acceptance rate, token reduction after the guard, and the residual risk:
accepted rewrites that still fail bidirectional entailment or have cosine < 0.80.
Run locally: python guard_analysis.py ../runs_gpu/e3
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(sys.argv[1] if len(sys.argv) > 1 else "../runs_gpu/e3")
SEED = 42


def main() -> None:
    frames = [pd.read_csv(p, low_memory=False) for p in sorted(D.glob("eval_items*.csv"))]
    R = pd.concat(frames, ignore_index=True).drop_duplicates(["model", "decoding", "tier", "id"])
    R["accepted"] = (R.tok_out < R.tok_in) & R.numbers_kept.astype(bool) & R.verbatim_kept.astype(bool)
    R["g_tok_out"] = np.where(R.accepted, R.tok_out, R.tok_in)
    R["g_change_pct"] = 100 * (R.g_tok_out - R.tok_in) / R.tok_in
    R["risky"] = R.accepted & (~R.entail_bidir.astype(bool) | (R.cos < 0.80))
    rng = np.random.default_rng(SEED)

    def ci(x):
        x = np.asarray(x, float)
        m = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
        return round(float(np.percentile(m, 2.5)), 2), round(float(np.percentile(m, 97.5)), 2)

    rows = []
    for (m, dec, t), d in R.groupby(["model", "decoding", "tier"]):
        lo, hi = ci(d.g_change_pct)
        rows.append({
            "model": m, "decoding": dec, "tier": t, "n": len(d),
            "raw_mean_change_pct": round(d.tok_change_pct.mean(), 2),
            "raw_unsafe_rate": round(float((~d.numbers_kept.astype(bool) | ~d.verbatim_kept.astype(bool)
                                            | (d.tok_out > d.tok_in)).mean()), 3),
            "accepted": round(d.accepted.mean(), 3),
            "guarded_mean_change_pct": round(d.g_change_pct.mean(), 2), "ci_lo": lo, "ci_hi": hi,
            "guarded_pooled_reduction_pct": round(100 * (1 - d.g_tok_out.sum() / d.tok_in.sum()), 2),
            "residual_risky_rate": round(d.risky.mean(), 3),
            "residual_risky_share_of_accepted": round(d.risky.sum() / max(d.accepted.sum(), 1), 3),
        })
    S = pd.DataFrame(rows)
    S.to_csv(D / "guard_summary.csv", index=False)
    R.to_csv(D / "eval_items_guarded.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 200):
        print(S[S.decoding == "common"].to_string(index=False))


if __name__ == "__main__":
    main()
