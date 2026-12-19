"""P2-9c (exploratory, post hoc): how much can the strict answer-format rule change the model comparison?

Upper bound: every first-pass answer that failed the format rule (format_ok == False) is counted as correct, as if a
perfectly lenient grader had read it. Pooled E_correct = mean E_req / accuracy, so the bound is exact for pooled
values. Compares accuracy and E_correct rankings, the accuracy-energy Pareto front and the smallest-adequate pick
(lowest E_correct within 5 pp of the best accuracy) under strict and lenient-bound grading.
Usage: python analysis/p2_grading_sensitivity.py   ->  outputs/p2_9/grading_sensitivity.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

P2 = Path(__file__).resolve().parent.parent
g = pd.read_csv(P2 / "runs_gpu" / "p2" / "graded.csv", dtype={"pred": str}, keep_default_na=False)
g = g[g["pass"].astype(int) == 1].copy()
flag = lambda s: s.astype(str).str.lower().isin(["true", "1", "1.0"])
g["correct"], g["format_ok"] = flag(g.correct), flag(g.format_ok)
g["lenient"] = g.correct | ~g.format_ok
per = pd.read_csv(P2 / "outputs" / "p2" / "p2_5_model_task.csv")
pooled = per[per.task == "pooled"].set_index("model")

agg = g.groupby("model").agg(acc_strict=("correct", "mean"), acc_lenient=("lenient", "mean"),
                             format_fail=("format_ok", lambda s: 1 - s.mean()))
agg = agg.join(pooled[["E_req", "accuracy", "E_correct"]])
assert np.allclose(agg.acc_strict, agg.accuracy, atol=1e-9), "graded.csv and frozen outputs disagree"
agg["ec_strict"] = agg.E_correct
agg["ec_lenient"] = agg.E_req / agg.acc_lenient


def front(acc, ec):
    return {m for m in acc.index if not any((acc[o] >= acc[m]) and (ec[o] <= ec[m]) and
                                            ((acc[o] > acc[m]) or (ec[o] < ec[m])) for o in acc.index if o != m)}


def pick(acc, ec):
    ok = acc[acc >= acc.max() - 0.05 - 1e-9].index
    return ec[ok].idxmin()


res = {
    "tau_accuracy_strict_vs_lenient": kendalltau(agg.acc_strict, agg.acc_lenient).statistic,
    "tau_Ecorrect_strict_vs_lenient": kendalltau(agg.ec_strict, agg.ec_lenient).statistic,
    "max_accuracy_gain_pp": float((agg.acc_lenient - agg.acc_strict).max() * 100),
    "model_max_gain": (agg.acc_lenient - agg.acc_strict).idxmax(),
    "pareto_strict": sorted(front(agg.acc_strict, agg.ec_strict)),
    "pareto_lenient": sorted(front(agg.acc_lenient, agg.ec_lenient)),
    "pick_strict": pick(agg.acc_strict, agg.ec_strict),
    "pick_lenient": pick(agg.acc_lenient, agg.ec_lenient),
    "Ecorrect_spread_strict": float(agg.ec_strict.max() / agg.ec_strict.min()),
    "Ecorrect_spread_lenient": float(agg.ec_lenient.max() / agg.ec_lenient.min()),
}
agg.round(4).to_csv(P2 / "outputs" / "p2_9" / "grading_sensitivity.csv")
pd.Series(res).to_json(P2 / "outputs" / "p2_9" / "grading_sensitivity_summary.json", indent=1)
print(agg[["format_fail", "acc_strict", "acc_lenient", "ec_strict", "ec_lenient"]].round(3).sort_values("ec_strict").to_string())
for k, v in res.items():
    print(f"{k}: {v}")
