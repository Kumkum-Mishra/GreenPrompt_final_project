"""E1 analysis: per-token energy coefficients, compressor cost lines, break-even, and the FT-Rewriter choice.

Net energy per request = (block joules - idle power with the model loaded x block seconds) / requests in block.
Idle = mean of the settled idle windows (the first 20 s window after activity is dropped: it reads 2-5 W high).
Target model (per model):  E = e0 + c_p*T_in + c_d*T_out  (+ c_x*T_in*T_out if it lowers leave-one-text-out error)
Compressor (per compressor): E_rw = a + b*L   (L = Llama-3.2 tokens of the compressor's input)
Break-even length for removing a fraction r of input tokens at one use: L* = a / (c_p*r - b), exists if c_p*r > b
Per-prompt saving at one use (FT prompts): S = c_p*dT_in - E_rw  (output length held fixed; E4 measures the rest)
Pre-registered FT choice (E3 report §5): the student with the larger mean S over the 80 prompts and both models.
Break-even with the interaction term: L*(T_out) = a / ((c_p + c_x*T_out)*r - b); reuse threshold N*; joint bootstrap CIs.
CIs: bootstrap over blocks (2,000 resamples, seed 42).
Run locally: python e1_analyze.py ../runs_gpu/e1
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(sys.argv[1] if len(sys.argv) > 1 else "../runs_gpu/e1")
SEED = 42
B = 2000


def ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(X, y, rcond=None)[0]


def design(d: pd.DataFrame, inter: bool) -> np.ndarray:
    cols = [np.ones(len(d)), d.t_in_mean.values, d.t_out_mean.values]
    if inter:
        cols.append(d.t_in_mean.values * d.t_out_mean.values)
    return np.column_stack(cols)


def boot(d: pd.DataFrame, fn, rng) -> np.ndarray:
    return np.array([fn(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(B)])


def ci(a: np.ndarray) -> tuple[float, float]:
    return float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))


def main() -> None:
    rng = np.random.default_rng(SEED)
    tb = pd.read_csv(D / "target_blocks.csv")
    # settled idle: the first 20 s window after activity is elevated (card still cooling), so it is dropped
    il = pd.read_csv(D / "idle.csv")
    settled = il[il.i >= 1].groupby("label").mean_w.mean().to_dict()
    tb["idle_loaded_w"] = tb.model.map(lambda m: settled[f"loaded_{m}"])
    tb["e_net"] = (tb.joules - tb.idle_loaded_w * tb.seconds) / tb.reps
    tb["e_gross"] = tb.joules / tb.reps
    coef_rows, fits = [], {}
    for model, d in tb.groupby("model"):
        # interaction kept only if leave-one-text-out RMSE improves
        rmse = {}
        for inter in (False, True):
            errs = []
            for k in d.text.unique():
                tr, te = d[d.text != k], d[d.text == k]
                beta = ols(design(tr, inter), tr.e_net.values)
                errs.append((design(te, inter) @ beta - te.e_net.values) ** 2)
            rmse[inter] = float(np.sqrt(np.concatenate(errs).mean()))
        inter = rmse[True] < 0.95 * rmse[False]
        X, y = design(d, inter), d.e_net.values
        beta = ols(X, y)
        r2 = 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        bs = boot(d, lambda s: ols(design(s, inter), s.e_net.values), rng)
        names = ["e0", "c_p", "c_d"] + (["c_x"] if inter else [])
        row = {"model": model, "n_blocks": len(d), "interaction_kept": inter, "r2": round(float(r2), 4),
               "loto_rmse_no_inter": round(rmse[False], 3), "loto_rmse_inter": round(rmse[True], 3)}
        for i, nm in enumerate(names):
            lo, hi = ci(bs[:, i])
            row[nm] = float(beta[i])
            row[nm + "_lo"], row[nm + "_hi"] = lo, hi
        # decode/prefill cost ratio at the mean context (with interaction: c_d + c_x*mean T_in)
        mt = d.t_in_mean.mean()
        ratio = lambda b: (b[2] + (b[3] * mt if inter else 0)) / b[1]  # noqa: E731
        row["cd_over_cp_at_mean_context"] = float(ratio(beta))
        row["ratio_lo"], row["ratio_hi"] = ci(np.array([ratio(b) for b in bs]))
        row["mean_idle_loaded_w"] = float(d.idle_loaded_w.mean())
        row["mean_power_w"] = float((d.joules / d.seconds).mean())
        coef_rows.append(row)
        fits[model] = (beta, inter, mt)
    C = pd.DataFrame(coef_rows)
    C.to_csv(D / "e1_coefficients.csv", index=False)
    print(C.T.to_string())

    cb = pd.read_csv(D / "compressor_blocks.csv")
    co = pd.read_csv(D / "compressor_outputs.csv")
    cb["idle_w"] = cb.compressor.map(lambda c: settled["compressor_" + c.removeprefix("ft_")])
    cb["e_net"] = (cb.joules - cb.idle_w * cb.seconds) / cb.reps
    cb = cb.merge(co[["compressor", "item", "L_out", "guard_accept"]], on=["compressor", "item"])
    cb["dT"] = np.where(cb.guard_accept, cb.L - cb.L_out, 0).clip(min=0)
    cb["r"] = cb.dT / cb.L
    comp_rows = []
    for comp, d in cb.groupby("compressor"):
        X = np.column_stack([np.ones(len(d)), d.L.values])
        ab = ols(X, d.e_net.values)
        bs = boot(d, lambda s: ols(np.column_stack([np.ones(len(s)), s.L.values]), s.e_net.values), rng)
        r_mean = float(d.dT.sum() / d.L.sum())
        row = {"compressor": comp, "n": len(d), "a_J": ab[0], "a_lo": ci(bs[:, 0])[0], "a_hi": ci(bs[:, 0])[1],
               "b_J_per_token": ab[1], "b_lo": ci(bs[:, 1])[0], "b_hi": ci(bs[:, 1])[1],
               "r_pooled": r_mean, "accept_rate": float(d.guard_accept.mean()),
               "mean_seconds_per_call": float((d.seconds / d.reps).mean())}
        for model, (beta, inter, mt) in fits.items():
            cp = beta[1]
            tag = model.split(":")[0].split(".")[0]
            row[f"cp_r_minus_b_{tag}"] = cp * r_mean - ab[1]
            row[f"L_star_{tag}"] = ab[0] / (cp * r_mean - ab[1]) if cp * r_mean > ab[1] else np.inf
        comp_rows.append(row)
    K = pd.DataFrame(comp_rows)
    K.to_csv(D / "e1_compressor_fit.csv", index=False)
    print(K.T.to_string())

    # per-prompt saving at one use for the FT students, and the pre-registered choice
    ft = cb[cb.compressor.str.startswith("ft_")].copy()
    choice = []
    for model, (beta, inter, mt) in fits.items():
        ft[f"S_{model}"] = beta[1] * ft.dT - ft.e_net
        for comp, d in ft.groupby("compressor"):
            s = d[f"S_{model}"]
            bs = boot(d, lambda x: x[f"S_{model}"].mean(), rng)
            choice.append({"compressor": comp, "model": model, "mean_S_J": float(s.mean()),
                           "S_lo": ci(bs)[0], "S_hi": ci(bs)[1], "share_positive": float((s > 0).mean()),
                           "mean_E_rw_J": float(d.e_net.mean()), "mean_input_saving_J": float((beta[1] * d.dT).mean())})
    Ch = pd.DataFrame(choice)
    Ch.to_csv(D / "e1_ft_choice.csv", index=False)
    print(Ch.to_string(index=False))
    pick = Ch.groupby("compressor").mean_S_J.mean().idxmax()
    (D / "e1_ft_choice.json").write_text(json.dumps({"rule": "larger mean S over 80 prompts and both models",
                                                     "mean_S_by_compressor": Ch.groupby("compressor").mean_S_J.mean().to_dict(),
                                                     "chosen": pick}, indent=2))
    print("chosen FT student:", pick)
    ft.to_csv(D / "e1_ft_items.csv", index=False)

    # Break-even with uncertainty. With the interaction term, removing one input token also makes each output
    # token cheaper, so the saving per removed token is c_p + c_x*T_out and L*(T_out) = a / ((c_p + c_x*T_out)*r - b).
    # Joint bootstrap: resample target blocks (c_p, c_x) and compressor blocks (a, b, r) together.
    # N* (reuse threshold, output unchanged) = mean E_rw / ((c_p + c_x*T_out) * mean dT_in) over the compressor's prompts.
    rows = []
    for comp, d in cb.groupby("compressor"):
        for model, (beta, inter, mt) in fits.items():
            tdm = tb[tb.model == model]
            stats = []
            for i in range(B + 1):
                td = tdm if i == 0 else tdm.iloc[rng.integers(0, len(tdm), len(tdm))]
                cd_ = d if i == 0 else d.iloc[rng.integers(0, len(d), len(d))]
                bt = ols(design(td, inter), td.e_net.values)
                ab = ols(np.column_stack([np.ones(len(cd_)), cd_.L.values]), cd_.e_net.values)
                r = cd_.dT.sum() / cd_.L.sum()
                out = []
                for t_out in (0, 64, 256):
                    k = bt[1] + (bt[3] * t_out if inter else 0.0)
                    den = k * r - ab[1]
                    out.append(ab[0] / den if den > 0 else np.inf)
                    out.append(cd_.e_net.mean() / (k * cd_.dT.mean()) if cd_.dT.mean() > 0 else np.inf)
                stats.append(out)
            st = np.array(stats)
            row = {"compressor": comp, "model": model}
            for j, t_out in enumerate((0, 64, 256)):
                for q, nm in ((2 * j, "L_star"), (2 * j + 1, "N_star")):
                    v = st[1:, q]
                    fin = np.isfinite(v)
                    row[f"{nm}_Tout{t_out}"] = st[0, q]
                    row[f"{nm}_Tout{t_out}_lo"] = float(np.percentile(v[fin], 2.5)) if fin.mean() > 0.975 else np.nan
                    row[f"{nm}_Tout{t_out}_hi"] = float(np.percentile(v[fin], 97.5)) if fin.mean() > 0.975 else np.inf
                    row[f"{nm}_Tout{t_out}_share_finite"] = float(fin.mean())
            rows.append(row)
    BE = pd.DataFrame(rows)
    BE.to_csv(D / "e1_breakeven.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(BE.round(1).T.to_string())


if __name__ == "__main__":
    main()
