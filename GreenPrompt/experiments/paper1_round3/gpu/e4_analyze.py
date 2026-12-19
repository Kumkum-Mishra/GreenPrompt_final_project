"""E4 / E5 / E6 analysis (preregistration.md §5). Runs locally.

Usage: python e4_analyze.py <runs_gpu/e4> <runs_gpu/e1>

Builds one row per (model, item, condition): net target energy per request E, compressor net energy per call C,
T_in, T_out, correctness; then
  e4_cells.csv      per model x workload x level x condition: mean E, saving S = E_I0 - E_k - C (CI), dT_in, dT_out,
                    rebound R, accuracy, paired accuracy difference, exact McNemar p, Wilcoxon p
  e4_guard.csv      accuracy guard per model x workload x condition (pooled over levels, cluster bootstrap)
  e4_breakeven.csv  H4: observed break-even level vs predicted L* (E1 a, b, c_p; observed r)
  e4_h5.csv         H5: output control vs original in workload B, per level
  e4_h6.csv         H6: accounting model refit on E1 + calibration half, predicted vs observed S on the test half
  e4_e6.csv         E6: decision rule vs never / always, test half
  e4_icc.csv        test-retest reliability of net energy (pass 2 vs pass 1)
"""
from __future__ import annotations

import json
import re
import string
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

B, SEED, MARGIN = 10_000, 42, -0.05
COMP_E1 = {"I3": "llmlingua2"}  # I2 is mapped at run time from e4 meta (ft_v2 or ft_v2_base)


# ---------- scoring ----------
def norm(s: str) -> str:
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def f1(pred: str, gold: str) -> float:
    p, g = norm(pred).split(), norm(gold).split()
    common = sum((Counter(p) & Counter(g)).values())
    if not p or not g or common == 0:
        return float(p == g)
    pr, rc = common / len(p), common / len(g)
    return 2 * pr * rc / (pr + rc)


def first_line(s: str) -> str:
    s = s.strip()
    return s.split("\n")[0].strip() if s else s


def score_a(out: str, golds: list[str]) -> tuple[float, float, float]:
    ans = first_line(out)
    em = max(float(norm(ans) == norm(g)) for g in golds)
    ff = max(f1(ans, g) for g in golds)
    cont = max(float(norm(g) in norm(out)) for g in golds)
    return em, ff, cont


NUMRE = re.compile(r"-?\d[\d,]*\.?\d*")


def score_b(out: str, gold: str) -> float:
    m = re.findall(r"answer is\s*:?\s*\$?\s*(-?\d[\d,]*\.?\d*)", out, flags=re.IGNORECASE)
    cand = m[-1] if m else (NUMRE.findall(out)[-1] if NUMRE.findall(out) else None)
    if cand is None:
        return 0.0
    try:
        return float(abs(float(cand.replace(",", "").rstrip(".")) - float(gold)) < 1e-6)
    except ValueError:
        return 0.0


# ---------- helpers ----------
def cluster_boot(df: pd.DataFrame, fn, rng, cluster: str = "base", b: int = B) -> np.ndarray:
    groups = {k: g for k, g in df.groupby(cluster)}
    keys = list(groups)
    out = np.empty(b)
    for i in range(b):
        pick = rng.integers(0, len(keys), len(keys))
        out[i] = fn(pd.concat([groups[keys[j]] for j in pick], ignore_index=True))
    return out


def fast_boot_mean(x: np.ndarray, rng, b: int = B) -> tuple[float, float]:
    """Bootstrap CI of a mean when each row is its own cluster (one row per base item)."""
    if len(x) == 0:
        return np.nan, np.nan
    idx = rng.integers(0, len(x), (b, len(x)))
    m = x[idx].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def mcnemar_exact(a: np.ndarray, b: np.ndarray) -> float:
    n01, n10 = int(((a == 1) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
    return 1.0 if n01 + n10 == 0 else float(binomtest(n10, n01 + n10, 0.5).pvalue)


def holm(p: pd.Series) -> pd.Series:
    order = p.sort_values().index
    m, adj, run = len(p), pd.Series(index=p.index, dtype=float), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * p[i]))
        adj[i] = run
    return adj


def fit_ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


# ---------- build ----------
def build(D: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    items = pd.read_csv(D / "e4_items.csv")
    V = pd.read_csv(D / "e4_variants.csv")
    bl = pd.read_csv(D / "e4_blocks.csv")
    idl = pd.read_csv(D / "e4_idle.csv")
    meta = json.loads((D / "meta.json").read_text())
    idl = idl[idl.i >= 1].copy()  # settled idle: the first window of each idle period reads high
    # primary: loaded idle interpolated in time between the settled windows of that model's session (the card warms
    # over a long session); sensitivity: the session mean
    if "t0" in idl.columns:
        idl["t_mid"] = idl.t0 + idl.seconds / 2
    idle_mean = {m: idl[idl.label.str.contains(m, regex=False)].mean_w.mean() for m in bl.model.unique()}
    bl["idle_w_mean"] = bl.model.map(idle_mean)
    bl["idle_w"] = np.nan
    for m in bl.model.unique():
        if "t0" not in idl.columns or idl.t0.isna().all():  # older idle files have no timestamps
            bl.loc[bl.model == m, "idle_w"] = idle_mean[m]
            continue
        im = idl[idl.label.str.contains(m, regex=False)].sort_values("t_mid")
        sel = bl.model == m
        bl.loc[sel, "idle_w"] = np.interp(bl.loc[sel, "t_start"] + bl.loc[sel, "seconds"] / 2, im.t_mid, im.mean_w)
    bl["E_idle_mean"] = (bl.joules - bl.idle_w_mean * bl.seconds) / bl.reps
    bl["E"] = (bl.joules - bl.idle_w * bl.seconds) / bl.reps
    bl["E_gross"] = bl.joules / bl.reps
    p1 = bl[bl["pass"] == 1]
    rows = []
    vmap = V.set_index(["item", "condition"])
    for model in p1.model.unique():
        b0 = p1[p1.model == model].set_index(["item", "condition"])
        for (it, c), v in vmap.iterrows():
            src = (it, "I0") if (c != "I0" and bool(v.same_as_I0)) else (it, c)
            if src not in b0.index:
                continue
            r = b0.loc[src]
            rows.append({"model": model, "item": it, "condition": c, "reused_I0": src[1] == "I0" and c != "I0",
                         "E": r.E, "E_gross": r.E_gross, "E_idle_mean": r.E_idle_mean, "mean_w": r.mean_w, "T_in": r.t_in_mean, "T_out": r.t_out_mean,
                         "cap_hit": r.cap_hit_rate, "out": str(r.output_first) if pd.notna(r.output_first) else "",
                         "C": float(v.comp_net_j), "accepted": bool(v.accepted), "L_prompt": v.L_prompt, "L_I0": v.L_I0})
    R = pd.DataFrame(rows).merge(items[["item", "workload", "base", "level", "answers", "seg_tok", "q_tok"]], on="item")
    sc = []
    for r in R.itertuples():
        golds = json.loads(r.answers)
        if r.workload == "A":
            em, ff, cont = score_a(r.out, golds)
            sc.append((em, ff, cont, cont))  # primary for A: answer-contained (EM penalises full-sentence answers)
        else:
            acc = score_b(r.out, golds[0])
            sc.append((np.nan, np.nan, np.nan, acc))
    R[["em", "f1", "contained", "correct"]] = pd.DataFrame(sc, index=R.index)
    base = R[R.condition == "I0"].set_index(["model", "item"])
    for col in ["E", "E_idle_mean", "T_in", "T_out", "correct"]:
        R[col + "_0"] = [base.loc[(m, i), col] for m, i in zip(R.model, R.item)]
    R["S"] = R.E_0 - R.E - R.C
    R["S_idle_mean"] = R.E_idle_mean_0 - R.E_idle_mean - R.C  # sensitivity: session-mean idle
    R["S_target"] = R.E_0 - R.E
    R["dT_in"] = R.T_in - R.T_in_0
    R["dT_out"] = R.T_out - R.T_out_0
    R["d_acc"] = R.correct - R.correct_0
    return R, bl, meta


def main() -> None:
    D, E1 = Path(sys.argv[1]), Path(sys.argv[2])
    rng = np.random.default_rng(SEED)
    R, bl, meta = build(D)
    R.to_csv(D / "e4_rows.csv", index=False)
    C1 = pd.read_csv(E1 / "e1_coefficients.csv").set_index("model")
    K1 = pd.read_csv(E1 / "e1_compressor_fit.csv").set_index("compressor")
    comp_e1 = dict(COMP_E1, I2=f"ft_{meta.get('ft', 'v2')}")

    # ---- cells ----
    cells = []
    for (m, w, lv, c), d in R.groupby(["model", "workload", "level", "condition"]):
        cp = C1.loc[m, "c_p"]
        cd = C1.loc[m, "c_d"]
        lo, hi = fast_boot_mean(d.S.values, rng)
        dE = d.E - d.E_0
        try:
            pw = float(wilcoxon(d.E, d.E_0).pvalue) if c != "I0" and (dE != 0).any() else np.nan
        except ValueError:
            pw = np.nan
        a_lo, a_hi = fast_boot_mean(d.d_acc.values, rng)
        shorten = d.dT_in.mean() < 0
        cells.append({"model": m, "workload": w, "level": lv, "condition": c, "n": len(d),
                      "changed_share": float((~d.reused_I0).mean()) if c != "I0" else 0.0,
                      "E_mean": d.E.mean(), "E0_mean": d.E_0.mean(), "C_mean": d.C.mean(),
                      "S_mean": d.S.mean(), "S_lo": lo, "S_hi": hi, "S_mean_idle_mean": d.S_idle_mean.mean(), "S_pct_of_E0": 100 * d.S.mean() / d.E_0.mean(),
                      "share_S_pos": float((d.S > 0).mean()), "wilcoxon_p": pw,
                      "T_in": d.T_in.mean(), "dT_in": d.dT_in.mean(), "T_out": d.T_out.mean(), "dT_out": d.dT_out.mean(),
                      "rebound_R": (cd * d.dT_out.mean()) / (cp * abs(d.dT_in.mean())) if shorten else np.nan,
                      "cap_hit": d.cap_hit.mean(), "acc": d.correct.mean(), "acc0": d.correct_0.mean(),
                      "d_acc": d.d_acc.mean(), "d_acc_lo": a_lo, "d_acc_hi": a_hi,
                      "mcnemar_p": mcnemar_exact(d.correct_0.values, d.correct.values) if c != "I0" else np.nan,
                      "f1": d.f1.mean(), "contained": d.contained.mean()})
    Cells = pd.DataFrame(cells)
    for fam, g in Cells[Cells.condition != "I0"].groupby(["model", "workload"]):
        Cells.loc[g.index, "mcnemar_p_holm"] = holm(g.mcnemar_p.fillna(1.0))
        Cells.loc[g.index, "wilcoxon_p_holm"] = holm(g.wilcoxon_p.fillna(1.0))
    Cells.round(4).to_csv(D / "e4_cells.csv", index=False)

    # ---- accuracy guard (pooled over levels, cluster = base item) ----
    guard = []
    for (m, w, c), d in R[R.condition != "I0"].groupby(["model", "workload", "condition"]):
        bs = cluster_boot(d, lambda x: x.d_acc.mean(), rng, b=2000)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        guard.append({"model": m, "workload": w, "condition": c, "n": len(d), "d_acc": d.d_acc.mean(),
                      "lo": lo, "hi": hi, "passes_guard": lo > MARGIN, "mcnemar_p": mcnemar_exact(d.correct_0.values,
                                                                                                    d.correct.values)})
    G = pd.DataFrame(guard)
    G.round(4).to_csv(D / "e4_guard.csv", index=False)

    # ---- H4 break-even ----
    be = []
    for (m, w, c), d in Cells[Cells.condition.isin(["I2", "I3", "I5"])].groupby(["model", "workload", "condition"]):
        d = d.sort_values("level")
        pos = (d.S_lo > 0).values
        obs = next((lv for k, lv in enumerate(d.level) if pos[k:].all()), None)
        rr = R[(R.model == m) & (R.workload == w) & (R.condition == c)]
        seg = rr.q_tok if c == "I2" else (rr.L_I0 if c == "I5" else rr.seg_tok)
        r_obs = float((-rr.dT_in).clip(lower=0).sum() / max(seg.sum(), 1))
        row = {"model": m, "workload": w, "condition": c, "observed_break_even_level": obs, "r_observed": r_obs,
               "levels_with_S_ci_above_0": ",".join(str(x) for x in d.level[pos])}
        if c in comp_e1 and comp_e1[c] in K1.index:
            a, b = K1.loc[comp_e1[c], "a_J"], K1.loc[comp_e1[c], "b_J_per_token"]
            cp = C1.loc[m, "c_p"]
            row.update({"a_J": a, "b_J_per_token": b, "c_p": cp, "cp_r_minus_b": cp * r_obs - b,
                        "L_star_pred_segment_tokens": a / (cp * r_obs - b) if cp * r_obs > b else np.inf})
        be.append(row)
    pd.DataFrame(be).round(5).to_csv(D / "e4_breakeven.csv", index=False)

    # ---- H5 output control in workload B ----
    h5 = Cells[(Cells.condition == "I4")][["model", "workload", "level", "n", "E0_mean", "E_mean", "S_mean", "S_lo",
                                          "S_hi", "S_pct_of_E0", "dT_out", "acc0", "acc", "d_acc", "mcnemar_p_holm",
                                          "cap_hit"]]
    h5.round(4).to_csv(D / "e4_h5.csv", index=False)

    # ---- H6: refit on E1 + calibration half; predict on test half ----
    bases = sorted(R.base.unique())
    cal = set(pd.Series(bases).sample(frac=0.5, random_state=SEED))
    R["half"] = np.where(R.base.isin(cal), "cal", "test")
    e1b = pd.read_csv(E1 / "target_blocks.csv")
    e1b["E"] = (e1b.joules - e1b.idle_loaded_w * e1b.seconds) / e1b.reps
    h6, e6 = [], []
    for m in R.model.unique():
        inter = bool(C1.loc[m, "interaction_kept"])
        cal_rows = R[(R.model == m) & (R.half == "cal") & ~R.reused_I0]
        tin = np.concatenate([e1b[e1b.model == m].t_in_mean.values, cal_rows.T_in.values])
        tout = np.concatenate([e1b[e1b.model == m].t_out_mean.values, cal_rows.T_out.values])
        y = np.concatenate([e1b[e1b.model == m].E.values, cal_rows.E.values])
        X = lambda ti, to: np.column_stack([np.ones(len(ti)), ti, to] + ([ti * to] if inter else []))  # noqa: E731
        beta = fit_ols(X(tin, tout), y)
        te = R[(R.model == m) & (R.half == "test") & (R.condition != "I0")].copy()
        pe = X(te.T_in.values, te.T_out.values) @ beta
        pe0 = X(te.T_in_0.values, te.T_out_0.values) @ beta
        te["S_pred"] = pe0 - pe - te.C
        ch = te[~te.reused_I0]
        if len(ch):
            ss = ((ch.S - ch.S_pred) ** 2).sum()
            st = ((ch.S - ch.S.mean()) ** 2).sum()
            agree = int((np.sign(ch.S) == np.sign(ch.S_pred)).sum())
            h6.append({"model": m, "n_test_changed": len(ch), "r2_S": 1 - ss / st, "sign_agree": agree / len(ch),
                       "binom_p": float(binomtest(agree, len(ch), 0.5, alternative="greater").pvalue),
                       "coef": json.dumps([round(float(x), 6) for x in beta])})
        # E6: ex-ante prediction from calibration-half means per (condition, workload, level)
        calm = R[(R.model == m) & (R.half == "cal")].groupby(["condition", "workload", "level"]).agg(
            dT_in=("dT_in", "mean"), dT_out=("dT_out", "mean"), C=("C", "mean")).to_dict("index")
        gp = G[(G.model == m) & G.passes_guard]
        passed = set(zip(gp.workload, gp.condition))
        tt = R[(R.model == m) & (R.half == "test")]
        for c in sorted(R.condition.unique()):
            if c == "I0":
                continue
            for w in ["A", "B"]:
                sub = tt[(tt.workload == w) & (tt.condition == c)]
                if sub.empty:
                    continue
                k = [calm.get((c, w, lv)) for lv in sub.level]
                s_hat = np.array([-(beta[1] * v["dT_in"] + beta[2] * v["dT_out"]) - v["C"] if v else -np.inf
                                  for v in k])
                apply = (s_hat > 0) & ((w, c) in passed)
                E_rule = np.where(apply, sub.E + sub.C, sub.E_0).sum()
                acc_rule = np.where(apply, sub.correct, sub.correct_0).mean()
                e6.append({"model": m, "workload": w, "condition": c, "n": len(sub), "applied_share": apply.mean(),
                           "E_never": sub.E_0.sum(), "E_always": (sub.E + sub.C).sum(), "E_rule": E_rule,
                           "acc_never": sub.correct_0.mean(), "acc_always": sub.correct.mean(), "acc_rule": acc_rule,
                           "guard_passed_on_cal": (w, c) in passed})
    pd.DataFrame(h6).round(4).to_csv(D / "e4_h6.csv", index=False)
    pd.DataFrame(e6).round(4).to_csv(D / "e4_e6.csv", index=False)

    # ---- test-retest ICC(2,1) on net energy ----
    icc = []
    p2 = bl[bl["pass"] == 2]
    for m in p2.model.unique():
        a1 = bl[(bl["pass"] == 1) & (bl.model == m)].set_index(["item", "condition"]).E
        a2 = p2[p2.model == m].set_index(["item", "condition"]).E
        j = pd.concat([a1, a2], axis=1, join="inner").values
        n, k = j.shape
        gm = j.mean()
        msr = k * ((j.mean(1) - gm) ** 2).sum() / (n - 1)
        msc = n * ((j.mean(0) - gm) ** 2).sum() / (k - 1)
        sse = ((j - j.mean(1, keepdims=True) - j.mean(0, keepdims=True) + gm) ** 2).sum()
        mse = sse / ((n - 1) * (k - 1))
        icc.append({"model": m, "n_pairs": n, "icc_2_1": (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n),
                    "mean_abs_rel_diff": float(np.mean(np.abs(j[:, 1] - j[:, 0]) / j[:, 0]))})
    pd.DataFrame(icc).round(4).to_csv(D / "e4_icc.csv", index=False)

    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(Cells[["model", "workload", "level", "condition", "n", "changed_share", "E0_mean", "S_mean", "S_lo",
                     "S_hi", "dT_in", "dT_out", "acc0", "acc", "mcnemar_p_holm"]].round(3).to_string(index=False))
        print(G.round(3).to_string(index=False))
        print(pd.DataFrame(be).round(4).to_string(index=False))
        print(pd.DataFrame(h6).to_string(index=False))
        print(pd.DataFrame(e6).round(3).to_string(index=False))
        print(pd.DataFrame(icc).to_string(index=False))


if __name__ == "__main__":
    main()
