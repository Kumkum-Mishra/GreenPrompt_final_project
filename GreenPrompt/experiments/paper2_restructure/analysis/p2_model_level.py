"""P2-9b (exploratory, post hoc): model-level inference for the rank hypotheses H1, H1b and H3.

The preregistered intervals resample benchmark items, so they describe measurement uncertainty in E_correct for
these 14 models. They do not describe uncertainty from which models were sampled. This script adds two model-level
summaries computed across the 14 models:
  * one-sided permutation p (10,000 permutations) for tau > 0 (H1, H1b) or tau < 0.8 (H3, shifted null not
    defined, so only the bootstrap is reported for H3);
  * a percentile 95% interval from resampling models with replacement (2,000 resamples).
Reads outputs/p2/p2_6_attributes.csv only. Usage: python analysis/p2_model_level.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

P2 = Path(__file__).resolve().parent.parent
a = pd.read_csv(P2 / "outputs" / "p2" / "p2_6_attributes.csv")
rng = np.random.default_rng(42)
tau = lambda x, y: kendalltau(x, y).statistic
neg_ec = -a.E_correct.values
pairs = {"H1": (a.catalogue_score.values, neg_ec), "H1b": (a.measured_composite.values, neg_ec),
         "H3": (-a.c_d.values, neg_ec)}
rows = []
for h, (x, y) in pairs.items():
    obs = tau(x, y)
    boot = []
    for _ in range(2000):
        i = rng.integers(0, len(x), len(x))
        if len(np.unique(i)) > 2:
            boot.append(tau(x[i], y[i]))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    if h == "H3":
        p = np.nan
    else:
        null = np.array([tau(rng.permutation(x), y) for _ in range(10_000)])
        p = (1 + np.sum(null >= obs)) / (1 + len(null))
    rows.append({"hypothesis": h, "tau": obs, "model_boot_lo": lo, "model_boot_hi": hi, "perm_p_one_sided": p})
out = pd.DataFrame(rows).round(4)
(P2 / "outputs" / "p2_9").mkdir(exist_ok=True)
out.to_csv(P2 / "outputs" / "p2_9" / "model_level.csv", index=False)
print(out.to_string(index=False))
