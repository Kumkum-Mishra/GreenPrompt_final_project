"""Reviewer 2 comment 5 and Reviewer 1 comment 3: re-analysis of the old Experiment 2 (40 CodeCarbon rows).

The 40 rows are 20 prompts x 2 backends (FLAN-T5 in-process, local Ollama LLM), so they are not independent.
This script:
  1. reports r(tokens, GCS) (Spearman and Pearson);
  2. recomputes Williams' t and Steiger's Z correctly and reproduces the round-2 bug in the Steiger code;
  3. replaces both with a prompt-clustered bootstrap (resample prompts, keep both backend rows), 10,000 resamples;
  4. reports correlations within each backend (n = 20 each);
  5. redoes the split-half weight refit split by prompt (not by row), with the refitted weights, over 1,000 random
     prompt splits as well as the seed-42 split;
  6. reports average power per row (energy / time), the Reviewer 2 comment 2 check.
Usage: python r25_exp2_reanalysis.py  (writes to ../runs_legacy/r25/)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "experiments/earlier_rounds/paper1_carbon_optimization/02_carbon_score_check/data/gcs_energy_paired.csv"
OUT = Path(__file__).resolve().parents[1] / "runs_legacy" / "r25"
SEED, B = 42, 10_000
GRID = np.round(np.arange(0.5, 2.01, 0.1), 2)


def sp(x, y) -> float:
    return float(stats.spearmanr(x, y).statistic)


def williams(r12, r13, r23, n):
    det = 1 - r12**2 - r13**2 - r23**2 + 2 * r12 * r13 * r23
    rbar = (r12 + r13) / 2
    t = (r12 - r13) * np.sqrt((n - 1) * (1 + r23) / (2 * ((n - 1) / (n - 3)) * det + rbar**2 * (1 - r23) ** 3))
    return float(t), float(2 * stats.t.sf(abs(t), n - 3))


def steiger_correct(r12, r13, r23, n):
    """Steiger (1980) eq. 14 with the pooled rbar: covariance of z12 and z13."""
    rbar = (r12 + r13) / 2
    psi = r23 * (1 - 2 * rbar**2) - 0.5 * rbar**2 * (1 - 2 * rbar**2 - r23**2)
    s = psi / (1 - rbar**2) ** 2
    z = np.sqrt(n - 3) * (np.arctanh(r12) - np.arctanh(r13)) / np.sqrt(2 - 2 * s)
    return float(z), float(2 * stats.norm.sf(abs(z)))


def mrr(r12, r13, r23, n):
    """Meng, Rosenthal and Rubin (1992) Z."""
    r2 = (r12**2 + r13**2) / 2
    f = min(1.0, (1 - r23) / (2 * (1 - r2)))
    h = (1 - f * r2) / (1 - r2)
    z = (np.arctanh(r12) - np.arctanh(r13)) * np.sqrt((n - 3) / (2 * (1 - r23) * h))
    return float(z), float(2 * stats.norm.sf(abs(z)))


def steiger_round2_bug(r12, r13, r23, n):
    """The round-2 code (revision_2/.../round2_final_gcs_and_leakage.py): psi = |R| (the determinant), which is
    not Steiger's covariance term, inside a Meng-style (1 - r23) denominator."""
    det = 1 - r12**2 - r13**2 - r23**2 + 2 * r12 * r13 * r23
    rbar = (r12 + r13) / 2
    psi = det / ((1 - rbar**2) ** 2)
    z = (np.arctanh(r12) - np.arctanh(r13)) / np.sqrt(2 * (1 - r23) * psi / (n - 3))
    return float(z), float(2 * stats.norm.sf(abs(z)))


def gcs_with(d, wp, wt):
    return d.tokens * d.prompt_type.map(wp).fillna(d.prompt_weight) * d.task_type.map(wt).fillna(d.task_weight)


def fit_weights(train: pd.DataFrame):
    """Same coordinate search as round 2 (grid 0.5-2.0, types with >= 2 rows), but the caller splits by prompt."""
    wp = train.groupby("prompt_type").prompt_weight.first().to_dict()
    wt = train.groupby("task_type").task_weight.first().to_dict()
    pf = [k for k, n in train.prompt_type.value_counts().items() if n >= 2]
    tf = [k for k, n in train.task_type.value_counts().items() if n >= 2]
    best = sp(gcs_with(train, wp, wt), train.energy_kwh)
    for _ in range(4):
        improved = False
        for store, names in ((wp, pf), (wt, tf)):
            for k in names:
                cur, bw = store[k], store[k]
                for w in GRID:
                    store[k] = float(w)
                    r = sp(gcs_with(train, wp, wt), train.energy_kwh)
                    if np.isfinite(r) and r > best + 1e-12:
                        best, bw, improved = r, float(w), True
                store[k] = bw if bw != cur else cur
        if not improved:
            break
    return wp, wt


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(SRC)
    d = d[d.energy_source == "codecarbon"].reset_index(drop=True)
    assert len(d) == 40 and d.prompt_id.nunique() == 20
    d["power_w"] = d.energy_kwh * 3.6e6 / d.inference_time_s
    n = len(d)
    rng = np.random.default_rng(SEED)
    res = {}

    # 1-2. predictor correlation and the parametric tests
    r12, r13, r23 = sp(d.tokens, d.energy_kwh), sp(d.gcs, d.energy_kwh), sp(d.tokens, d.gcs)
    res["spearman"] = {"tokens_energy": r12, "gcs_energy": r13, "tokens_gcs": r23,
                       "pearson_tokens_gcs": float(np.corrcoef(d.tokens, d.gcs)[0, 1])}
    res["tests_n40_on_spearman"] = {"williams": williams(r12, r13, r23, n), "steiger_1980_correct": steiger_correct(r12, r13, r23, n),
                                    "meng_rosenthal_rubin": mrr(r12, r13, r23, n),
                                    "steiger_round2_code_bug": steiger_round2_bug(r12, r13, r23, n)}

    # 3. prompt-clustered bootstrap
    prompts = d.prompt_id.unique()
    groups = {p: d[d.prompt_id == p] for p in prompts}
    bs = []
    for _ in range(B):
        s = pd.concat([groups[p] for p in rng.choice(prompts, len(prompts))], ignore_index=True)
        bs.append((sp(s.tokens, s.energy_kwh), sp(s.gcs, s.energy_kwh)))
    bs = np.array(bs)
    delta = bs[:, 0] - bs[:, 1]
    res["prompt_cluster_bootstrap"] = {
        "rho_tokens_ci": list(np.nanpercentile(bs[:, 0], [2.5, 97.5])),
        "rho_gcs_ci": list(np.nanpercentile(bs[:, 1], [2.5, 97.5])),
        "delta_tokens_minus_gcs": r12 - r13, "delta_ci": list(np.nanpercentile(delta, [2.5, 97.5])),
        "two_sided_p": float(min(1, 2 * min(np.nanmean(delta <= 0), np.nanmean(delta >= 0))))}

    # 4. within each backend
    wb = []
    for m, g in d.groupby("method_label"):
        row = {"backend": m, "n": len(g), "rho_tokens_energy": sp(g.tokens, g.energy_kwh),
               "rho_gcs_energy": sp(g.gcs, g.energy_kwh), "rho_time_energy": sp(g.inference_time_s, g.energy_kwh),
               "mean_power_w": g.power_w.mean(), "min_power_w": g.power_w.min(), "max_power_w": g.power_w.max()}
        b2 = []
        for _ in range(2000):
            s = g.sample(len(g), replace=True, random_state=int(rng.integers(1e9)))
            b2.append((sp(s.tokens, s.energy_kwh), sp(s.gcs, s.energy_kwh)))
        b2 = np.array(b2)
        row["rho_tokens_ci"] = list(np.round(np.nanpercentile(b2[:, 0], [2.5, 97.5]), 3))
        row["rho_gcs_ci"] = list(np.round(np.nanpercentile(b2[:, 1], [2.5, 97.5]), 3))
        wb.append(row)
    pd.DataFrame(wb).round(4).to_csv(OUT / "within_backend.csv", index=False)
    res["within_backend"] = wb

    # 5. split-half refit by prompt
    def split_eval(train_p, test_p):
        tr, te = d[d.prompt_id.isin(train_p)], d[d.prompt_id.isin(test_p)]
        wp, wt = fit_weights(tr)
        return (sp(te.tokens, te.energy_kwh), sp(te.gcs, te.energy_kwh), sp(gcs_with(te, wp, wt), te.energy_kwh), wp, wt)

    perm = np.random.default_rng(SEED).permutation(prompts)
    t_rho, g_rho, f_rho, wp, wt = split_eval(perm[:10], perm[10:])
    pub_p = d.groupby("prompt_type").prompt_weight.first().to_dict()
    pub_t = d.groupby("task_type").task_weight.first().to_dict()
    wtab = [{"kind": "prompt_type", "label": k, "published": pub_p[k], "refit_on_half_A": v} for k, v in wp.items()] + \
           [{"kind": "task_type", "label": k, "published": pub_t[k], "refit_on_half_A": v} for k, v in wt.items()]
    pd.DataFrame(wtab).to_csv(OUT / "refit_weights_seed42_prompt_split.csv", index=False)
    res["split_by_prompt_seed42"] = {"heldout_rho_tokens": t_rho, "heldout_rho_gcs_published": g_rho,
                                     "heldout_rho_gcs_refit": f_rho}
    reps = []
    r2 = np.random.default_rng(SEED + 1)
    for _ in range(1000):
        p = r2.permutation(prompts)
        reps.append(split_eval(p[:10], p[10:])[:3])
    reps = np.array(reps, dtype=float)
    res["split_by_prompt_1000"] = {
        "median_heldout_rho_tokens": float(np.nanmedian(reps[:, 0])),
        "median_heldout_rho_gcs_published": float(np.nanmedian(reps[:, 1])),
        "median_heldout_rho_gcs_refit": float(np.nanmedian(reps[:, 2])),
        "share_refit_beats_tokens": float(np.nanmean(reps[:, 2] > reps[:, 0])),
        "share_refit_beats_published": float(np.nanmean(reps[:, 2] > reps[:, 1]))}
    res["round2_split_note"] = ("round-2 halves were split by row: 15 prompts in A, 15 in B, 10 in both. Its 'refit' "
                                "held-out rho 0.371 equals the published GCS because that refit searched one global "
                                "scale per weight family, and a global scale cannot change a Spearman correlation.")
    # 6. power
    res["power_w_by_backend"] = d.groupby("method_label").power_w.describe().round(2).to_dict("index")
    (OUT / "r25_results.json").write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps(res, indent=2, default=lambda x: round(float(x), 4)))


if __name__ == "__main__":
    main()
