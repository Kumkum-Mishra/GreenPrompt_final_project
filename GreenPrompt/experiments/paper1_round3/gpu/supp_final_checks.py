"""Supplementary analysis for the final manuscript checks (not part of the frozen E4 scripts).

1. E2 / Table 7: every predictor evaluated with the same procedure: in-sample R^2, 10-fold cross-validated R^2
   (5 repeats, seed 42), and a 95% CI for the cross-validated R^2 from an item bootstrap of the out-of-fold
   predictions (10,000 resamples), plus a 95% item-bootstrap CI for in-sample R^2.
2. E4 / Table 12: break-even L* with kappa = c_p + c_x * T_out (the form in the preregistration text and in
   Equation 5), next to the k = c_p form computed by the frozen script; T_out = mean original output length.
3. E4 / Table 12: rebound ratio R, simplified (c_d dT_out / c_p |dT_in|) and exact from Equation (1):
   R = sum_i (c_d + c_x T_in,k) dT_out / sum_i (c_p + c_x T_out,0) |dT_in|  (item-level, exact decomposition).
4. E6: confirms which quantities the decision rule uses (ex-ante, calibration-half cell means).

Usage: python supp_final_checks.py <runs_gpu>   ->  writes <runs_gpu>/supp/*.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e2_analyze as e2  # noqa: E402

SEED, B = 42, 10_000


def oof_pred(X, y, rng, folds=10):
    idx = rng.permutation(len(y))
    pred = np.empty(len(y))
    for f in range(folds):
        te = idx[f::folds]
        tr = np.setdiff1d(idx, te)
        beta = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
        pred[te] = X[te] @ beta
    return pred


def r2_of(y, p):
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def table7(R: Path, out: Path) -> None:
    import yaml
    D = R / "e2"
    pw = yaml.safe_load((e2.W / "prompt_weights.yaml").read_text())
    tw = yaml.safe_load((e2.W / "task_weights.yaml").read_text())
    items = pd.read_csv(D / "e2_items.csv")
    items["gcs"] = (items.tok_dataset * items.style_raw.map(lambda s: float(pw[e2.map_prompt_type(s)]))
                    * items.task.map(lambda s: float(tw[e2.map_task_type(s)])) * e2.K_SCALE)
    bl = pd.read_csv(D / "e2_blocks.csv")
    il = pd.read_csv(D / "idle.csv")
    bl["idle_loaded_w"] = bl.model.map(lambda m: il[(il.i >= 1) & il.label.str.endswith(m)].mean_w.mean())
    bl["e_net"] = (bl.joules - bl.idle_loaded_w * bl.seconds) / bl.reps
    d_all = bl.merge(items[["item", "style", "task", "gcs"]], on="item").rename(
        columns={"t_in_mean": "t_in", "t_out_mean": "t_out"})
    rows = []
    for model, d in d_all.groupby("model"):
        d = d.reset_index(drop=True)
        y, n = d.e_net.values, len(d)
        for spec, terms in e2.MODELS.items():
            X = e2.X_of(d, terms)
            rng = np.random.default_rng(SEED)
            preds = [oof_pred(X, y, rng) for _ in range(5)]
            cv = float(np.mean([r2_of(y, p) for p in preds]))
            ib = [rng.integers(0, n, n) for _ in range(B)]
            cvb = np.array([np.mean([r2_of(y[i], p[i]) for p in preds]) for i in ib])
            isb = np.array([e2.r2(X[i], y[i]) for i in ib[:2000]])
            rows.append({"model": model, "spec": spec, "terms": " + ".join(terms), "r2": e2.r2(X, y),
                         "r2_lo": np.percentile(isb, 2.5), "r2_hi": np.percentile(isb, 97.5), "cv_r2": cv,
                         "cv_lo": np.percentile(cvb, 2.5), "cv_hi": np.percentile(cvb, 97.5)})
    T = pd.DataFrame(rows)
    T.round(4).to_csv(out / "table7_cv_r2.csv", index=False)
    print(T.round(4).to_string(index=False))


def table12(R: Path, out: Path) -> None:
    C = pd.read_csv(R / "e1" / "e1_coefficients.csv").set_index("model")
    K = pd.read_csv(R / "e1" / "e1_compressor_fit.csv").set_index("compressor")
    be = pd.read_csv(R / "e4" / "e4_breakeven.csv")
    rows = pd.read_csv(R / "e4" / "e4_rows.csv")
    comp = {"I2": "ft_v2", "I3": "llmlingua2"}
    o = []
    for r in be[be.condition.isin(comp)].itertuples():
        c = C.loc[r.model]
        a, b = K.loc[comp[r.condition], "a_J"], K.loc[comp[r.condition], "b_J_per_token"]
        rr = rows[(rows.model == r.model) & (rows.workload == r.workload) & (rows.condition == "I0")]
        tout0 = rr.T_out.mean()
        kap = c.c_p + c.c_x * tout0
        o.append({"model": r.model, "workload": r.workload, "condition": r.condition, "r_obs": r.r_observed,
                  "T_out0_mean": tout0, "L_star_kcp_frozen": r.L_star_pred_segment_tokens,
                  "kappa": kap, "kappa_r_minus_b": kap * r.r_observed - b,
                  "L_star_kappa": a / (kap * r.r_observed - b) if kap * r.r_observed > b else np.inf})
    L = pd.DataFrame(o)
    L.round(5).to_csv(out / "table12_lstar_kappa.csv", index=False)
    print(L.round(4).to_string(index=False))

    rb = []
    for (m, w, lv), d in rows[rows.condition == "I3"].groupby(["model", "workload", "level"]):
        c = C.loc[m]
        if d.dT_in.mean() >= 0:
            continue
        simp = (c.c_d * d.dT_out.mean()) / (c.c_p * abs(d.dT_in.mean()))
        num = ((c.c_d + c.c_x * d.T_in) * d.dT_out).sum()
        den = ((c.c_p + c.c_x * d.T_out_0) * (-d.dT_in)).sum()
        rb.append({"model": m, "workload": w, "level": lv, "dT_in": d.dT_in.mean(), "dT_out": d.dT_out.mean(),
                   "R_simplified": simp, "R_exact": num / den, "rel_diff_pct": 100 * (num / den - simp) / abs(simp)})
    Rb = pd.DataFrame(rb)
    Rb.round(4).to_csv(out / "table12_rebound_exact.csv", index=False)
    print(Rb.round(3).to_string(index=False))


if __name__ == "__main__" and len(sys.argv) == 2:
    R = Path(sys.argv[1])
    out = R / "supp"
    out.mkdir(exist_ok=True)
    table12(R, out)
    table7(R, out)


def gcs_over_tout(R: Path, out: Path) -> None:
    """Issue 5: Delta R^2 of the prompt score once output tokens are known (item bootstrap, 10,000)."""
    import yaml
    D = R / "e2"
    pw = yaml.safe_load((e2.W / "prompt_weights.yaml").read_text())
    tw = yaml.safe_load((e2.W / "task_weights.yaml").read_text())
    items = pd.read_csv(D / "e2_items.csv")
    items["gcs"] = (items.tok_dataset * items.style_raw.map(lambda s: float(pw[e2.map_prompt_type(s)]))
                    * items.task.map(lambda s: float(tw[e2.map_task_type(s)])) * e2.K_SCALE)
    bl = pd.read_csv(D / "e2_blocks.csv")
    il = pd.read_csv(D / "idle.csv")
    bl["idle_loaded_w"] = bl.model.map(lambda m: il[(il.i >= 1) & il.label.str.endswith(m)].mean_w.mean())
    bl["e_net"] = (bl.joules - bl.idle_loaded_w * bl.seconds) / bl.reps
    d_all = bl.merge(items[["item", "gcs"]], on="item").rename(columns={"t_out_mean": "t_out"})
    rows = []
    for model, d in d_all.groupby("model"):
        d = d.reset_index(drop=True)
        y, n = d.e_net.values, len(d)
        Xa, Xb = e2.X_of(d, ["t_out", "gcs"]), e2.X_of(d, ["t_out"])
        rng = np.random.default_rng(SEED)
        bs = np.array([e2.r2(Xa[i], y[i]) - e2.r2(Xb[i], y[i]) for i in (rng.integers(0, n, n) for _ in range(B))])
        rows.append({"model": model, "delta_r2_gcs_given_tout": e2.r2(Xa, y) - e2.r2(Xb, y),
                     "lo": np.percentile(bs, 2.5), "hi": np.percentile(bs, 97.5)})
    T = pd.DataFrame(rows)
    T.round(5).to_csv(out / "gcs_over_tout.csv", index=False)
    print(T.round(5).to_string(index=False))


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "gcs":
    gcs_over_tout(Path(sys.argv[1]), Path(sys.argv[1]) / "supp")
