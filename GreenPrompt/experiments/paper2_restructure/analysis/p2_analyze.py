"""Paper 2 analysis (P2-4 coefficients, P2-5 accuracy/energy/verbosity, P2-6 construct validity, P2-7 policies,
and the P2-2 MCDM toolkit re-run on measured criteria). Implements preregistration.md §3-§6. Frozen (SHA-256 in
preregistration_hashes.txt) before any GPU result is copied to the local machine.

Inputs
  <runs>/<model_dir>/{meta.json, calib_blocks.csv, bench_blocks.csv, idle.csv}   from gpu/p2_run.py
  <runs>/graded.csv                                                             from gpu/grade_all.py
  gpu/items/items.csv, p2_1_catalogue/candidate_pool.csv, analysis/dgmes_weights.csv (all frozen)
Outputs: <out>/*.csv and <out>/summary.json
Usage:   python p2_analyze.py --runs <runs/p2> --out <analysis/out> [--B 2000]

Fixed definitions (decided before data):
  * Net energy of a block = joules - P_idle(model) * seconds; P_idle = mean of the model's settled loaded-idle
    windows (the first 20 s window of every idle period is dropped). Per request = net / reps. Pass 1 is the analysis
    pass; pass 2 (10% retest) is used only for ICC(2,1).
  * E_correct = sum of E_req over items / number of correct items (per task, and pooled over the four tasks).
    A model with no correct item in a set has E_correct = +inf there.
  * Decode speed = sum(t_out) / sum(decode_s); latency = median prefill_s; both on the benchmark prompts.
  * Model size for H4 = active parameters (total parameters reported as a sensitivity). Pairs with equal size are
    skipped.
  * Catalogue score (H1) = GMES form over the 14 models: mean of [context min-max x100,
    cost_eff = 100 - (price_in min-max x100 + price_out min-max x100)/2].
    Measured composite (H1b) = mean of [speed, 100 - latency, context, cost_eff], each min-max x100.
  * Split: 50/50 by item, stratified by task, seed 42 (sorted item ids, then sample frac 0.5 per task).
  * Answers "agree" (cascade): GSM8K numeric equality; MMLU same letter; SQuAD same normalised answer
    (grade._norm); MBPP same code after removing comments, blank lines and trailing spaces.
    If fewer than two models are adequate for a task, the cascade is not evaluable there and that task counts as
    a failed sign prediction for H5.
  * Bootstrap: items resampled with replacement within task; B = 2,000; percentile 95% intervals.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

HERE = Path(__file__).resolve().parent
P2 = HERE.parent
sys.path.insert(0, str(P2 / "gpu"))
sys.path.insert(0, str(P2 / "p2_2_robustness"))
from grade import _norm  # noqa: E402
import mcdm  # noqa: E402

SEED, MARGIN_PP, ADEQ_PP = 42, -5.0, 5.0
TASKS = ["gsm8k", "mmlu", "squad", "mbpp"]
SMALL = "ministral-3:3b"


# ----------------------------------------------------------------------------------------------- loading
def load(runs: Path):
    items = pd.read_csv(P2 / "gpu" / "items" / "items.csv", dtype={"gold": str})
    pool = pd.read_csv(P2 / "p2_1_catalogue" / "candidate_pool.csv").set_index("ollama_tag")
    graded = pd.read_csv(runs / "graded.csv", dtype={"pred": str}, keep_default_na=False)
    graded["correct"] = graded.correct.astype(str).str.lower().isin(["true", "1", "1.0"])
    bl, cal, idle_w, meta = [], [], {}, {}
    for d in sorted(p for p in runs.iterdir() if (p / "meta.json").exists()):
        mt = json.loads((d / "meta.json").read_text())
        tag = mt["model"]
        meta[tag] = mt
        il = pd.read_csv(d / "idle.csv")
        idle_w[tag] = float(il[il.i >= 1].mean_w.mean())
        if (d / "calib_blocks.csv").exists():
            c = pd.read_csv(d / "calib_blocks.csv")
            c["E"] = (c.joules - idle_w[tag] * c.seconds) / c.reps
            cal.append(c)
        b = pd.read_csv(d / "bench_blocks.csv", keep_default_na=False)
        b["E"] = (b.joules - idle_w[tag] * b.seconds) / b.reps
        bl.append(b.drop(columns=["response"]))
    bl = pd.concat(bl, ignore_index=True)
    cal = pd.concat(cal, ignore_index=True) if cal else pd.DataFrame()
    bl = bl.merge(graded[["model", "item", "pass", "correct", "pred"]], on=["model", "item", "pass"], how="left")
    models = [m for m in pool.index if m in meta]
    return items, pool.loc[models], bl, cal, idle_w, meta, models


# ----------------------------------------------------------------------------------------------- helpers
def boot_idx(task_of: np.ndarray, B: int, rng) -> list[np.ndarray]:
    groups = [np.flatnonzero(task_of == t) for t in TASKS if (task_of == t).any()]
    return [np.concatenate([rng.choice(g, len(g), replace=True) for g in groups]) for _ in range(B)]


def ci(a) -> tuple[float, float]:
    a = np.asarray(a, float)
    a = a[~np.isnan(a)]
    return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if len(a) else (np.nan, np.nan)


def mm(x, benefit=True):
    x = np.asarray(x, float)
    lo, hi = np.nanmin(x), np.nanmax(x)
    z = (x - lo) / (hi - lo) * 100 if hi > lo else np.full_like(x, 100.0)
    return z if benefit else 100 - z


def e_correct(E, C, idx):
    s, n = E[:, idx].sum(1), C[:, idx].sum(1)
    return np.where(n > 0, s / np.maximum(n, 1), np.inf)


def tau(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    return float(kendalltau(a[ok], b[ok]).statistic) if ok.sum() > 2 else np.nan


def perm_p_spearman(x, y, rng, n=10_000) -> tuple[float, float]:
    rho = spearmanr(x, y).statistic
    null = np.array([spearmanr(x, rng.permutation(y)).statistic for _ in range(n)])
    return float(rho), float((1 + (null >= rho).sum()) / (n + 1))


def code_norm(s: str) -> str:
    lines = [re.sub(r"#.*$", "", ln).rstrip() for ln in str(s).splitlines()]
    return "\n".join(ln for ln in lines if ln.strip())


def agree(task: str, a: str, b: str) -> bool:
    a, b = str(a), str(b)
    if task == "gsm8k":
        try:
            return a != "" and abs(float(a) - float(b)) < 1e-6
        except ValueError:
            return False
    if task == "mmlu":
        return a != "" and a == b
    if task == "squad":
        return _norm(a) != "" and _norm(a) == _norm(b)
    return code_norm(a) != "" and code_norm(a) == code_norm(b)


def holm(p: dict) -> dict:
    keys = [k for k, v in p.items() if v is not None and np.isfinite(v)]
    order = sorted(keys, key=lambda k: p[k])
    out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(order) - i) * p[k]))
        out[k] = run
    return out


# ----------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--B", type=int, default=2000)
    a = ap.parse_args()
    runs, out = Path(a.runs), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    items, pool, bl, cal, idle_w, meta, models = load(runs)
    M = len(models)
    S = {}  # summary

    # ---------------- matrices (pass 1), models x items
    p1 = bl[bl["pass"] == 1]
    its = items[items.item.isin(p1.item.unique())].sort_values("item").reset_index(drop=True)
    task_of = its.task.values
    def mat(col, fill=np.nan, dtype=float):
        piv = p1.pivot_table(index="model", columns="item", values=col, aggfunc="first")
        return piv.reindex(index=models, columns=its.item).values.astype(dtype) if dtype is not object else \
            p1.pivot(index="model", columns="item", values=col).reindex(index=models, columns=its.item).values
    E, C = mat("E"), mat("correct").astype(float)
    TOUT, DEC, PRE, TIN = mat("t_out"), mat("decode_s"), mat("prefill_s"), mat("t_in")
    PRED = p1.pivot(index="model", columns="item", values="pred").reindex(index=models, columns=its.item).values
    complete = ~np.isnan(E).any(0) & ~np.isnan(C).any(0)
    S["items_complete"] = int(complete.sum())
    its, task_of = its[complete].reset_index(drop=True), task_of[complete]
    E, C, TOUT, DEC, PRE, TIN, PRED = (x[:, complete] for x in (E, C, TOUT, DEC, PRE, TIN, PRED))
    allidx = np.arange(len(its))
    tidx = {t: np.flatnonzero(task_of == t) for t in TASKS}

    # ---------------- split
    cal_items = set()
    for t in TASKS:
        g = its[its.task == t].sort_values("item")
        cal_items |= set(g.sample(frac=0.5, random_state=SEED).item)
    is_cal = its.item.isin(cal_items).values
    cidx, xidx = np.flatnonzero(is_cal), np.flatnonzero(~is_cal)

    # ---------------- P2-4: coefficients
    coef = []
    for m in models:
        c = cal[cal.model == m]
        if len(c) < 5:
            continue
        X = np.column_stack([np.ones(len(c)), c.t_in_mean, c.t_out_mean, c.t_in_mean * c.t_out_mean])
        y = c.E.values
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        r2 = 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        bs = np.array([np.linalg.lstsq(X[i], y[i], rcond=None)[0] for i in
                       (rng.integers(0, len(y), len(y)) for _ in range(a.B))])
        row = {"model": m, "n_blocks": len(c), "r2": r2, "idle_w": idle_w[m]}
        for k, nm in enumerate(["e0", "c_p", "c_d", "c_x"]):
            row[nm], (row[nm + "_lo"], row[nm + "_hi"]) = beta[k], ci(bs[:, k])
        ratio = (beta[2] + beta[3] * c.t_in_mean.mean()) / (beta[1] + beta[3] * c.t_out_mean.mean())
        row["cd_over_cp_at_mean"] = ratio
        coef.append(row)
    coef = pd.DataFrame(coef).set_index("model").reindex(models)
    coef.round(6).to_csv(out / "p2_4_coefficients.csv")

    # ---------------- P2-5: per model x task
    rows = []
    for k, m in enumerate(models):
        for t in TASKS + ["pooled"]:
            ix = allidx if t == "pooled" else tidx[t]
            rows.append({"model": m, "task": t, "n": len(ix), "accuracy": C[k, ix].mean(), "E_req": E[k, ix].mean(),
                         "E_correct": e_correct(E[[k]], C[[k]], ix)[0], "t_out_mean": TOUT[k, ix].mean(),
                         "t_in_mean": TIN[k, ix].mean(),
                         "decode_tok_s": TOUT[k, ix].sum() / DEC[k, ix].sum(),
                         "latency_s_median": float(np.median(PRE[k, ix]))})
    per = pd.DataFrame(rows)
    per.round(5).to_csv(out / "p2_5_model_task.csv", index=False)
    pooled = per[per.task == "pooled"].set_index("model").reindex(models)

    # ICC(2,1) on retest items
    icc = []
    for m in models:
        q = bl[bl.model == m].pivot_table(index="item", columns="pass", values="E")
        if 2 not in q.columns:
            continue
        j = q.dropna().values
        n, kk = j.shape
        gm = j.mean()
        msr = kk * ((j.mean(1) - gm) ** 2).sum() / (n - 1)
        msc = n * ((j.mean(0) - gm) ** 2).sum() / (kk - 1)
        mse = ((j - j.mean(1, keepdims=True) - j.mean(0, keepdims=True) + gm) ** 2).sum() / ((n - 1) * (kk - 1))
        icc.append({"model": m, "n_pairs": n, "icc_2_1": (msr - mse) / (msr + (kk - 1) * mse + kk * (msc - mse) / n),
                    "mean_abs_rel_diff": float(np.mean(np.abs(j[:, 1] - j[:, 0]) / np.abs(j[:, 0])))})
    pd.DataFrame(icc).round(4).to_csv(out / "p2_5_icc.csv", index=False)

    # ---------------- attributes
    ctx = pool.context_length.values.astype(float)
    pin, pout = pool.price_in_per_M.values.astype(float), pool.price_out_per_M.values.astype(float)
    active = pool.active_params_B.values.astype(float)
    total = pool.params_B.values.astype(float)
    cost_eff = 100 - (mm(pin) + mm(pout)) / 2
    cat_score = (mm(ctx) + cost_eff) / 2

    def speed_lat(ix):
        sp = TOUT[:, ix].sum(1) / DEC[:, ix].sum(1)
        lat = np.median(PRE[:, ix], axis=1)
        return sp, lat

    def meas_score(ix):
        sp, lat = speed_lat(ix)
        return (mm(sp) + mm(lat, benefit=False) + mm(ctx) + cost_eff) / 4

    attrs = pd.DataFrame({"model": models, "context": ctx, "price_in": pin, "price_out": pout, "active_B": active,
                          "total_B": total, "catalogue_score": cat_score, "measured_composite": meas_score(allidx),
                          "speed_tok_s": speed_lat(allidx)[0], "latency_s": speed_lat(allidx)[1],
                          "E_correct": e_correct(E, C, allidx), "accuracy": C.mean(1),
                          "c_d": coef.c_d.values, "c_p": coef.c_p.values})
    attrs.round(6).to_csv(out / "p2_6_attributes.csv", index=False)

    # ---------------- bootstrap resamples (all items, stratified)
    BI = boot_idx(task_of, a.B, rng)
    Ec_b = np.array([e_correct(E, C, ix) for ix in BI])  # B x M
    hyp, pvals = {}, {}

    # H1, H1b
    ec0 = e_correct(E, C, allidx)
    t1 = tau(cat_score, -ec0)
    t1b = [tau(cat_score, -Ec_b[b]) for b in range(a.B)]
    hyp["H1"] = {"tau": t1, "ci": ci(t1b), "supported": ci(t1b)[0] > 0}
    pvals["H1"] = float(np.mean(np.array(t1b) <= 0))
    t1m = tau(meas_score(allidx), -ec0)
    t1mb = [tau(meas_score(ix), -Ec_b[b]) for b, ix in enumerate(BI)]
    hyp["H1b"] = {"tau": t1m, "ci": ci(t1mb), "supported": ci(t1mb)[0] > 0}
    pvals["H1b"] = float(np.mean(np.array(t1mb) <= 0))

    # H2
    ok = np.isfinite(coef.c_d.values)
    rho2, p2 = perm_p_spearman(pout[ok], coef.c_d.values[ok], rng)
    hyp["H2"] = {"rho": rho2, "p_one_sided": p2, "supported": p2 < 0.05}
    pvals["H2"] = p2

    # H3
    cd = coef.c_d.values
    t3 = tau(cd, ec0)
    t3b = [tau(cd, Ec_b[b]) for b in range(a.B)]
    hyp["H3"] = {"tau": t3, "ci": ci(t3b), "supported": ci(t3b)[1] < 0.8}
    pvals["H3"] = float(np.mean(np.array(t3b) >= 0.8))

    # H4
    rho4, p4 = perm_p_spearman(active[ok], cd[ok], rng)
    pair_rows, tasks_with = [], 0
    for size_name, size in (("active", active), ("total", total)):
        for t in TASKS:
            ecb = np.array([e_correct(E, C, ix[task_of[ix] == t]) for ix in BI])
            ec_t = e_correct(E, C, tidx[t])
            n_sig = 0
            for i in range(M):
                for j in range(M):
                    if size[i] < size[j]:
                        with np.errstate(invalid="ignore"):
                            d = ecb[:, i] - ecb[:, j]
                        lo, hi = ci(d)
                        sig = lo > 0
                        n_sig += sig
                        pair_rows.append({"size": size_name, "task": t, "smaller": models[i], "larger": models[j],
                                          "diff_E_correct": ec_t[i] - ec_t[j], "lo": lo, "hi": hi,
                                          "smaller_costs_more_sig": sig})
            if size_name == "active":
                tasks_with += n_sig >= 1
    pd.DataFrame(pair_rows).round(4).to_csv(out / "p2_6_h4_pairs.csv", index=False)
    hyp["H4"] = {"rho_active_cd": rho4, "p_one_sided": p4, "tasks_with_reversed_pair": int(tasks_with),
                 "supported": (p4 < 0.05) and tasks_with >= 2}
    pvals["H4a"] = p4

    # ---------------- calibration-half quantities (policies are fitted here)
    acc_cal = {t: C[:, cidx[task_of[cidx] == t]].mean(1) for t in TASKS}
    E_cal = {t: E[:, cidx[task_of[cidx] == t]].mean(1) for t in TASKS}
    large = int(np.argmax(C[:, cidx].mean(1)))
    adequate = {t: np.flatnonzero(acc_cal[t] >= acc_cal[t].max() - ADEQ_PP / 100) for t in TASKS}
    task_pick = {t: int(adequate[t][np.argmin(E_cal[t][adequate[t]])]) for t in TASKS}

    # H5 cascade
    casc, h5_ok = [], 0
    casc_E = np.full(len(its), np.nan)
    casc_C = np.full(len(its), np.nan)
    for t in TASKS:
        ad = adequate[t]
        if len(ad) < 2:
            casc.append({"task": t, "evaluable": False})
            continue
        s1, s2 = (int(x) for x in ad[np.argsort(E_cal[t][ad])[:2]])
        ix_t = tidx[t]
        ag = np.array([agree(t, PRED[s1, i], PRED[s2, i]) for i in ix_t])
        e_c = E[s1, ix_t] + E[s2, ix_t] + (~ag) * E[large, ix_t]
        c_c = np.where(ag, C[s1, ix_t], C[large, ix_t])
        casc_E[ix_t], casc_C[ix_t] = e_c, c_c
        cmask = is_cal[ix_t]
        qstar = 1 - (E[s1, ix_t][cmask].mean() + E[s2, ix_t][cmask].mean()) / E[large, ix_t][cmask].mean()
        q_test = 1 - ag[~cmask].mean()
        saving = E[large, ix_t][~cmask].mean() - e_c[~cmask].mean()
        pred_pos, obs_pos = q_test < qstar, saving > 0
        h5_ok += pred_pos == obs_pos
        casc.append({"task": t, "evaluable": True, "s1": models[s1], "s2": models[s2], "large": models[large],
                     "q_star_cal": qstar, "q_cal": 1 - ag[cmask].mean(), "q_test": q_test,
                     "saving_J_test": saving, "saving_pct_test": 100 * saving / E[large, ix_t][~cmask].mean(),
                     "predicted_saving": pred_pos, "observed_saving": obs_pos, "sign_correct": pred_pos == obs_pos,
                     "acc_cascade_test": c_c[~cmask].mean(), "acc_large_test": C[large, ix_t][~cmask].mean()})
    # exploratory (not preregistered): the two lowest-energy models on the calibration half, regardless of adequacy
    ex_E, ex_C, ex_rows = np.full(len(its), np.nan), np.full(len(its), np.nan), []
    for t in TASKS:
        s1, s2 = (int(x) for x in np.argsort(E_cal[t])[:2])
        ix_t = tidx[t]
        ag = np.array([agree(t, PRED[s1, i], PRED[s2, i]) for i in ix_t])
        ex_E[ix_t] = E[s1, ix_t] + E[s2, ix_t] + (~ag) * E[large, ix_t]
        ex_C[ix_t] = np.where(ag, C[s1, ix_t], C[large, ix_t])
        cmask = is_cal[ix_t]
        qstar = 1 - (E[s1, ix_t][cmask].mean() + E[s2, ix_t][cmask].mean()) / E[large, ix_t][cmask].mean()
        saving = E[large, ix_t][~cmask].mean() - ex_E[ix_t][~cmask].mean()
        ex_rows.append({"task": t, "evaluable": True, "variant": "exploratory_two_cheapest", "s1": models[s1],
                        "s2": models[s2], "large": models[large], "q_star_cal": qstar, "q_cal": 1 - ag[cmask].mean(),
                        "q_test": 1 - ag[~cmask].mean(), "saving_J_test": saving,
                        "saving_pct_test": 100 * saving / E[large, ix_t][~cmask].mean(),
                        "predicted_saving": (1 - ag[~cmask].mean()) < qstar, "observed_saving": saving > 0,
                        "sign_correct": ((1 - ag[~cmask].mean()) < qstar) == (saving > 0),
                        "acc_cascade_test": ex_C[ix_t][~cmask].mean(), "acc_large_test": C[large, ix_t][~cmask].mean()})
    for r in casc:
        r["variant"] = "preregistered"
    pd.DataFrame(casc + ex_rows).round(4).to_csv(out / "p2_7_cascade.csv", index=False)
    hyp["H5"] = {"tasks_sign_correct": int(h5_ok), "supported": h5_ok >= 3}

    # ---------------- H6 policies on the test half
    sp_c, lat_c = speed_lat(cidx)
    A_cal = np.column_stack([mm(sp_c), mm(lat_c, benefit=False), mm(ctx), cost_eff])
    dw = pd.read_csv(HERE / "dgmes_weights.csv").set_index("item").loc[its.item]
    Wd = dw[["w_speed", "w_latency", "w_context", "w_cost"]].values
    dg_pick = np.argmax(Wd @ A_cal.T, axis=1)
    cat_pick = int(np.argmax(cat_score))
    small = models.index(SMALL) if SMALL in models else int(np.argmin(active))
    choice = {"always_large": np.full(len(its), large), "always_small": np.full(len(its), small),
              "catalogue_gmes": np.full(len(its), cat_pick), "dgmes": dg_pick,
              "task_smallest_adequate": np.array([task_pick[t] for t in task_of])}
    pol_E = {k: E[v, allidx] for k, v in choice.items()}
    pol_C = {k: C[v, allidx] for k, v in choice.items()}
    pol_E["cascade"], pol_C["cascade"] = casc_E, casc_C
    pol_E["cascade_two_cheapest_exploratory"], pol_C["cascade_two_cheapest_exploratory"] = ex_E, ex_C
    Cm = np.where(C > 0, E, np.inf)
    orc = np.where(np.isfinite(Cm.min(0)), Cm.min(0), E.min(0))
    pol_E["oracle"], pol_C["oracle"] = orc, (C.max(0) > 0).astype(float)
    BX = boot_idx(task_of[xidx], a.B, rng)
    BX = [xidx[b] for b in BX]
    L_E, L_C = pol_E["always_large"], pol_C["always_large"]
    prow, sav_b = [], {}
    for k in pol_E:
        e, c = pol_E[k], pol_C[k]
        if np.isnan(e[xidx]).any():
            prow.append({"policy": k, "evaluable": False})
            continue
        sv = 1 - e[xidx].sum() / L_E[xidx].sum()
        da = 100 * (c[xidx].mean() - L_C[xidx].mean())
        sb = np.array([1 - e[ix].sum() / L_E[ix].sum() for ix in BX])
        db = np.array([100 * (c[ix].mean() - L_C[ix].mean()) for ix in BX])
        sav_b[k] = sb
        prow.append({"policy": k, "evaluable": True, "energy_J_per_item": e[xidx].mean(), "saving_vs_large": sv,
                     "saving_lo": ci(sb)[0], "saving_hi": ci(sb)[1], "accuracy": c[xidx].mean(), "d_acc_pp": da,
                     "d_acc_lo": ci(db)[0], "d_acc_hi": ci(db)[1], "guard_pass": ci(db)[0] > MARGIN_PP})
    pol = pd.DataFrame(prow)
    pol.round(5).to_csv(out / "p2_7_policies.csv", index=False)
    tp = pol.set_index("policy").loc["task_smallest_adequate"]
    d_dg = sav_b["dgmes"] - sav_b["task_smallest_adequate"]
    hyp["H6"] = {"task_policy_saving": tp.saving_vs_large, "task_policy_ci": (tp.saving_lo, tp.saving_hi),
                 "task_policy_guard": bool(tp.guard_pass),
                 "dgmes_minus_task_saving": float(np.mean(sav_b["dgmes"]) - np.mean(sav_b["task_smallest_adequate"])),
                 "dgmes_minus_task_ci": ci(d_dg),
                 "supported": bool(tp.saving_lo > 0 and tp.guard_pass and ci(d_dg)[0] <= 0)}
    pvals["H6"] = float(np.mean(sav_b["task_smallest_adequate"] <= 0))
    S["policy_choices"] = {"always_large": models[large], "always_small": models[small],
                           "catalogue_gmes": models[cat_pick], "task_pick": {t: models[v] for t, v in task_pick.items()},
                           "dgmes_pick_counts": pd.Series([models[i] for i in dg_pick]).value_counts().to_dict()}
    S["holm"] = holm(pvals)
    S["p_raw"] = pvals
    S["hypotheses"] = hyp

    # ---------------- §6: MCDM toolkit on measured criteria
    X = np.column_stack([ec0, C.mean(1), attrs.speed_tok_s, attrs.latency_s, (pin + pout) / 2, ctx])
    X[~np.isfinite(X)] = np.nanmax(X[np.isfinite(X[:, 0]), 0]) * 10
    ben = np.array([False, True, True, False, False, True])
    crit = ["E_correct", "accuracy", "speed", "latency", "price", "context"]
    w0 = np.full(6, 1 / 6)
    meths = {"saw_minmax": lambda W: mcdm.saw(X, ben, W, "minmax"), "saw_log": lambda W: mcdm.saw(X, ben, W, "logminmax"),
             "saw_rank": lambda W: mcdm.saw(X, ben, W, "rank"), "topsis": lambda W: mcdm.topsis(X, ben, W),
             "vikor": lambda W: mcdm.vikor(X, ben, W)}
    eq = {k: f(w0[None, :])[0] for k, f in meths.items()}
    mrows = [{"method": k, "top1": models[int(np.argmax(v))], **{f"rank_{models[i]}": int(r) + 1 for i, r in
              enumerate(mcdm.ranks_from_scores(v[None, :])[0])}} for k, v in eq.items()]
    pd.DataFrame(mrows).to_csv(out / "p2_mcdm_equal_weight.csv", index=False)
    ks = list(eq)
    pd.DataFrame([[tau(eq[i], eq[j]) for j in ks] for i in ks], index=ks, columns=ks).round(3).to_csv(
        out / "p2_mcdm_method_tau.csv")
    Wd6 = mcdm.dirichlet_weights(6, 10_000, SEED)
    sm = []
    for k, f in meths.items():
        b, er = mcdm.smaa(f, Wd6)
        for i, m in enumerate(models):
            sm.append({"method": k, "model": m, "b1": b[i, 0], "b_top3": b[i, :3].sum(), "expected_rank": er[i]})
    pd.DataFrame(sm).round(4).to_csv(out / "p2_mcdm_smaa.csv", index=False)
    st = [{"criterion": crit[j], "lo": lo, "hi": hi} for j in range(6)
          for lo, hi in [mcdm.stability_interval(meths["saw_minmax"], w0, j)]]
    pd.DataFrame(st).to_csv(out / "p2_mcdm_stability.csv", index=False)
    S["mcdm_top1"] = {k: models[int(np.argmax(v))] for k, v in eq.items()}

    S["models"] = models
    S["split"] = {"cal": int(is_cal.sum()), "test": int((~is_cal).sum())}
    (out / "summary.json").write_text(json.dumps(S, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({k: bool(v.get("supported")) for k, v in hyp.items()}, indent=1))
    print(pol.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
