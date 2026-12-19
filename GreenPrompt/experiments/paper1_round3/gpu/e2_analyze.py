"""E2 analysis (H2): does GCS, or prompt style and task, explain measured energy beyond tokens?

Per model, on per-prompt net energy per request (gross - loaded idle W x s, divided by repeats):
  M1 E ~ T_in                     M2 E ~ T_in + style + task       M3 E ~ GCS
  M4 E ~ T_in + T_out             M5 E ~ T_in + T_out + style + task   M6 E ~ T_out
R^2, adjusted R^2, 10-fold cross-validated R^2 (5 repeats); Delta R^2 with item bootstrap CIs (10,000, seed 42).
Spearman rho of energy with T_in, GCS, T_out and the style weight, with bootstrap CIs, and the paired bootstrap
difference rho(GCS) - rho(T_in) (replaces the Williams and Steiger tests).
Out-of-sample check of the E1 accounting model: predict E2 energy from the E1 coefficients (H6 preview).

Usage: python e2_analyze.py <runs_gpu/e2> [<runs_gpu/e1>]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[3]
W = ROOT / "backend" / "carbon" / "config"
sys.path.insert(0, str(ROOT / "experiments" / "earlier_rounds" / "paper1_carbon_optimization" / "01_prompt_style_test" / "scripts"))
from mappings import map_prompt_type, map_task_type  # noqa: E402

B, SEED, K_SCALE = 10_000, 42, 1e-5


def X_of(d: pd.DataFrame, terms: list[str]) -> np.ndarray:
    cols = [np.ones(len(d))]
    for t in terms:
        if t in ("style", "task"):
            cols.append(pd.get_dummies(d[t], drop_first=True).values.astype(float))
        else:
            cols.append(d[t].values[:, None].astype(float))
    return np.column_stack(cols)


def r2(X: np.ndarray, y: np.ndarray) -> float:
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    return 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def cv_r2(X: np.ndarray, y: np.ndarray, rng, folds: int = 10, reps: int = 5) -> float:
    out = []
    for _ in range(reps):
        idx = rng.permutation(len(y))
        pred = np.empty(len(y))
        for f in range(folds):
            te = idx[f::folds]
            tr = np.setdiff1d(idx, te)
            beta = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
            pred[te] = X[te] @ beta
        out.append(1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum())
    return float(np.mean(out))


MODELS = {"M1": ["t_in"], "M2": ["t_in", "style", "task"], "M3": ["gcs"], "M4": ["t_in", "t_out"],
          "M5": ["t_in", "t_out", "style", "task"], "M6": ["t_out"]}
DELTAS = {"style+task over T_in (M2-M1)": ("M2", "M1"), "T_out over T_in (M4-M1)": ("M4", "M1"),
          "style+task over T_in+T_out (M5-M4)": ("M5", "M4"), "GCS vs T_in (M3-M1)": ("M3", "M1")}


def ci(a) -> tuple[float, float]:
    return float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))


def main() -> None:
    D = Path(sys.argv[1])
    E1 = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    pw = yaml.safe_load((W / "prompt_weights.yaml").read_text())
    tw = yaml.safe_load((W / "task_weights.yaml").read_text())
    items = pd.read_csv(D / "e2_items.csv")
    items["w_style"] = items.style_raw.map(lambda s: float(pw[map_prompt_type(s)]))
    items["w_task"] = items.task.map(lambda s: float(tw[map_task_type(s)]))
    items["gcs"] = items.tok_dataset * items.w_style * items.w_task * K_SCALE
    bl = pd.read_csv(D / "e2_blocks.csv")
    il = pd.read_csv(D / "idle.csv")  # settled idle: drop the first 20 s window after activity (reads 2-5 W high)
    bl["idle_loaded_w"] = bl.model.map(lambda m: il[(il.i >= 1) & il.label.str.endswith(m)].mean_w.mean())
    bl["e_net"] = (bl.joules - bl.idle_loaded_w * bl.seconds) / bl.reps
    bl["e_gross"] = bl.joules / bl.reps
    d_all = bl.merge(items[["item", "style", "style_raw", "task", "tok_dataset", "w_style", "w_task", "gcs"]], on="item")
    d_all = d_all.rename(columns={"t_in_mean": "t_in", "t_out_mean": "t_out"})

    model_rows, delta_rows, rho_rows, style_rows, e1_rows = [], [], [], [], []
    for model, d in d_all.groupby("model"):
        d = d.reset_index(drop=True)
        y, n = d.e_net.values, len(d)
        rng = np.random.default_rng(SEED)
        Xs = {k: X_of(d, t) for k, t in MODELS.items()}
        for k, X in Xs.items():
            p = X.shape[1] - 1
            R = r2(X, y)
            model_rows.append({"model": model, "spec": k, "terms": " + ".join(MODELS[k]), "n": n, "k": p,
                               "r2": R, "adj_r2": 1 - (1 - R) * (n - 1) / (n - p - 1), "cv_r2": cv_r2(X, y, rng)})
        # bootstrap Delta R^2 and Spearman
        idx_b = [rng.integers(0, n, n) for _ in range(B)]
        R2b = {k: np.array([r2(X[i], y[i]) for i in idx_b]) for k, X in Xs.items()}
        base = {k: r2(X, y) for k, X in Xs.items()}
        for lab, (a, b) in DELTAS.items():
            lo, hi = ci(R2b[a] - R2b[b])
            delta_rows.append({"model": model, "comparison": lab, "delta_r2": base[a] - base[b], "lo": lo, "hi": hi})
        rho_b = {}
        for v in ["t_in", "gcs", "t_out", "w_style", "tok_dataset"]:
            rho = spearmanr(d[v], y).statistic
            rho_b[v] = np.array([spearmanr(d[v].values[i], y[i]).statistic for i in idx_b[:2000]])
            lo, hi = ci(rho_b[v])
            rho_rows.append({"model": model, "variable": v, "rho": rho, "lo": lo, "hi": hi})
        diff = rho_b["gcs"] - rho_b["t_in"]
        lo, hi = ci(diff)
        rho_rows.append({"model": model, "variable": "rho(GCS) - rho(T_in)",
                         "rho": spearmanr(d.gcs, y).statistic - spearmanr(d.t_in, y).statistic, "lo": lo, "hi": hi})
        g = d.groupby("style").agg(n=("item", "size"), t_in=("t_in", "mean"), t_out=("t_out", "mean"),
                                   e_net=("e_net", "mean"), cap_hit=("cap_hit_rate", "mean"),
                                   w_style=("w_style", "first")).reset_index()
        g.insert(0, "model", model)
        style_rows.append(g)
        # E1 coefficients predict E2 (out of sample)
        if E1 is not None and (E1 / "e1_coefficients.csv").exists():
            C = pd.read_csv(E1 / "e1_coefficients.csv").set_index("model")
            if model in C.index:
                c = C.loc[model]
                pred = c.e0 + c.c_p * d.t_in + c.c_d * d.t_out
                if bool(c.interaction_kept):
                    pred = pred + c.c_x * d.t_in * d.t_out
                e1_rows.append({"model": model, "r2_oos": 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum(),
                                "mape": float(np.mean(np.abs(pred - y) / y)), "mean_obs": float(y.mean()),
                                "mean_pred": float(pred.mean()),
                                # shares of the variable (token-driven) energy; the interaction counts as decode
                                "decode_share": float((c.c_d * d.t_out + (c.c_x * d.t_in * d.t_out if bool(c.interaction_kept) else 0)).sum()
                                                      / (pred - c.e0).sum()),
                                "prefill_share": float((c.c_p * d.t_in).sum() / (pred - c.e0).sum())})

    for name, rows in [("e2_models", model_rows), ("e2_delta_r2", delta_rows), ("e2_spearman", rho_rows),
                       ("e2_e1_check", e1_rows)]:
        if rows:
            pd.DataFrame(rows).round(4).to_csv(D / f"{name}.csv", index=False)
            print(f"\n== {name}\n", pd.DataFrame(rows).round(4).to_string(index=False))
    S = pd.concat(style_rows).round(2)
    S.to_csv(D / "e2_by_style.csv", index=False)
    print("\n== by style\n", S.to_string(index=False))
    print("\nT_in range per model:", d_all.groupby("model").t_in.describe().round(1).to_string())


if __name__ == "__main__":
    main()
