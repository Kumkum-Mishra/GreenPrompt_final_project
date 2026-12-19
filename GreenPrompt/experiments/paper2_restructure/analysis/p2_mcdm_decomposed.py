"""P2-9 (exploratory, post hoc): multi-criteria rankings with and without the energy criterion.

Reviewer concern: Section 4.6 ranked models on six measured criteria that included energy per correct answer
(E_correct), the quantity the selection is meant to find, so agreement on an energy-efficient winner is partly
circular. This script separates the two questions:

  Q1 (validation)   Do the five methods agree when energy is NOT an input, and does their choice turn out to be
                    energy-efficient when checked afterwards against measured E_correct?
                      - catalogue set   : price, context                       (what a public catalogue offers)
                      - operational set : accuracy, speed, latency, context    (measured, no energy, no price)
                      - operational+price: accuracy, speed, latency, price, context (the old six minus energy)
                      - decomposition   : speed+latency only; accuracy+context only (speed is physically linked to
                                          decode energy, so the operational set is checked without it)
  Q2 (decision analysis) What do the methods choose when E_correct is an explicit decision criterion?
                      - full six        : E_correct, accuracy, speed, latency, price, context (as in Section 4.6)
                      - outcome pair    : E_correct, accuracy

Not preregistered. Reads only frozen outputs of p2_analyze.py (outputs/p2/p2_6_attributes.csv); the frozen script
is not modified. Same methods, normalisations, Dirichlet weight sample (10,000, seed 42) and stability grid as §6.

Usage: python analysis/p2_mcdm_decomposed.py   (from experiments/paper2_restructure/)
Outputs: outputs/p2_9/{sets_summary.csv, winners.csv, method_tau.csv, smaa.csv, stability.csv,
                        external_validity.csv, summary.json}
"""
from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

HERE = Path(__file__).resolve().parent
P2 = HERE.parent
sys.path.insert(0, str(P2 / "p2_2_robustness"))
import mcdm  # noqa: E402

SEED = 42
N_W = 10_000
N_PERM = 10_000
ATTR = P2 / "outputs" / "p2" / "p2_6_attributes.csv"
OUT = P2 / "outputs" / "p2_9"

# column, benefit (True = higher is better)
CRIT = {
    "E_correct": ("E_correct", False),
    "accuracy": ("accuracy", True),
    "speed": ("speed_tok_s", True),
    "latency": ("latency_s", False),
    "price": ("price_mean", False),
    "context": ("context", True),
}
SETS = {
    "catalogue": (["price", "context"], "Q1 validation"),
    "operational": (["accuracy", "speed", "latency", "context"], "Q1 validation"),
    "operational_price": (["accuracy", "speed", "latency", "price", "context"], "Q1 validation"),
    # decomposition of the operational set: is the agreement with energy carried by timing or by accuracy?
    "timing_only": (["speed", "latency"], "Q1 decomposition"),
    "accuracy_context": (["accuracy", "context"], "Q1 decomposition"),
    "full_six": (["E_correct", "accuracy", "speed", "latency", "price", "context"], "Q2 decision analysis"),
    "outcome_pair": (["E_correct", "accuracy"], "Q2 decision analysis"),
}


def methods(X, ben):
    return {
        "saw_minmax": lambda W: mcdm.saw(X, ben, W, "minmax"),
        "saw_log": lambda W: mcdm.saw(X, ben, W, "logminmax"),
        "saw_rank": lambda W: mcdm.saw(X, ben, W, "rank"),
        "topsis": lambda W: mcdm.topsis(X, ben, W),
        "vikor": lambda W: mcdm.vikor(X, ben, W),
    }


def pareto(acc, ec):
    keep = []
    for i in range(len(acc)):
        dom = any(acc[j] >= acc[i] and ec[j] <= ec[i] and (acc[j] > acc[i] or ec[j] < ec[i])
                  for j in range(len(acc)) if j != i)
        keep.append(not dom)
    return np.array(keep)


def tau(a, b):
    return float(kendalltau(a, b).statistic)


def perm_p(score, target, rng):
    """One-sided model-level permutation p for tau(score, target) > 0 (models are the unit)."""
    obs = tau(score, target)
    null = np.array([tau(rng.permutation(score), target) for _ in range(N_PERM)])
    return obs, float((1 + np.sum(null >= obs)) / (1 + N_PERM))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    a = pd.read_csv(ATTR)
    a["price_mean"] = (a.price_in + a.price_out) / 2
    models = a.model.tolist()
    acc, ec = a.accuracy.values, a.E_correct.values
    front = pareto(acc, ec)
    ec_rank = pd.Series(ec).rank(method="min").astype(int).values  # 1 = lowest energy per correct answer
    rng = np.random.default_rng(SEED)

    summ, win_rows, tau_rows, smaa_rows, stab_rows, ext_rows = [], [], [], [], [], []
    S = {"models": models, "pareto_front": [m for m, f in zip(models, front) if f], "sets": {}}
    for name, (crits, question) in SETS.items():
        X = np.column_stack([a[CRIT[c][0]].values.astype(float) for c in crits])
        ben = np.array([CRIT[c][1] for c in crits])
        k = len(crits)
        w0 = np.full(k, 1 / k)
        meths = methods(X, ben)
        eq = {m: f(w0[None, :])[0] for m, f in meths.items()}
        winners = {m: models[int(np.argmax(v))] for m, v in eq.items()}
        for m, v in eq.items():
            r = mcdm.ranks_from_scores(v[None, :])[0]
            win_rows.append({"set": name, "method": m, "winner": winners[m],
                             **{f"rank_{models[i]}": int(r[i]) + 1 for i in range(len(models))}})
        taus = [tau(eq[i], eq[j]) for i, j in combinations(eq, 2)]
        for i, j in combinations(eq, 2):
            tau_rows.append({"set": name, "a": i, "b": j, "tau": tau(eq[i], eq[j])})

        W = mcdm.dirichlet_weights(k, N_W, SEED)
        b1_of_winner, top3_of_winner, pareto_share = [], [], []
        for m, f in meths.items():
            b, er = mcdm.smaa(f, W)
            wi = models.index(winners[m])
            b1_of_winner.append(b[wi, 0])
            top3_of_winner.append(b[wi, :3].sum())
            # share of weightings whose first-ranked model is on the accuracy-energy Pareto front
            pareto_share.append(float(b[front, 0].sum()))
            for i, mod in enumerate(models):
                smaa_rows.append({"set": name, "method": m, "model": mod, "b1": b[i, 0], "b_top3": b[i, :3].sum(),
                                  "expected_rank": er[i]})

        stab = []
        if k > 1:
            for j, c in enumerate(crits):
                lo, hi = mcdm.stability_interval(meths["saw_minmax"], w0, j)
                stab.append((c, lo, hi))
                stab_rows.append({"set": name, "criterion": c, "lo": lo, "hi": hi})

        row = {
            "set": name, "question": question, "criteria": ", ".join(crits),
            "energy_is_input": "E_correct" in crits,
            "distinct_winners": len(set(winners.values())),
            "winners": "; ".join(f"{m}={w}" for m, w in winners.items()),
            "modal_winner": pd.Series(list(winners.values())).mode().iloc[0],
            "tau_methods_min": min(taus), "tau_methods_max": max(taus),
            "b1_winner_min": min(b1_of_winner), "b1_winner_max": max(b1_of_winner),
            "top3_winner_min": min(top3_of_winner), "top3_winner_max": max(top3_of_winner),
            "share_first_on_pareto_min": min(pareto_share), "share_first_on_pareto_max": max(pareto_share),
            "stability_min_upper": min(h for _, _, h in stab) if stab else np.nan,
            "stability_min_upper_criterion": min(stab, key=lambda s: s[2])[0] if stab else "",
            "stability_max_lower": max(l for _, l, _ in stab) if stab else np.nan,
        }

        # External validity: only meaningful when energy is not an input.
        if "E_correct" not in crits:
            ext = {}
            for m, v in eq.items():
                t_obs, p = perm_p(v, -ec, rng)
                wi = models.index(winners[m])
                ext_rows.append({"set": name, "method": m, "tau_vs_neg_E_correct": t_obs, "perm_p_one_sided": p,
                                 "winner": winners[m], "winner_E_correct_rank": int(ec_rank[wi]),
                                 "winner_on_pareto": bool(front[wi]), "winner_accuracy": float(acc[wi]),
                                 "winner_E_correct_J": float(ec[wi])})
                ext[m] = (t_obs, p)
            ts = [t for t, _ in ext.values()]
            ps = [p for _, p in ext.values()]
            row.update({"ext_tau_min": min(ts), "ext_tau_max": max(ts), "ext_p_min": min(ps), "ext_p_max": max(ps)})
        summ.append(row)
        S["sets"][name] = {kk: (vv.item() if hasattr(vv, "item") else vv) for kk, vv in row.items()}

    pd.DataFrame(summ).round(4).to_csv(OUT / "sets_summary.csv", index=False)
    pd.DataFrame(win_rows).to_csv(OUT / "winners.csv", index=False)
    pd.DataFrame(tau_rows).round(4).to_csv(OUT / "method_tau.csv", index=False)
    pd.DataFrame(smaa_rows).round(4).to_csv(OUT / "smaa.csv", index=False)
    pd.DataFrame(stab_rows).round(4).to_csv(OUT / "stability.csv", index=False)
    pd.DataFrame(ext_rows).round(4).to_csv(OUT / "external_validity.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(S, indent=2, default=str))
    pd.set_option("display.width", 220)
    print(pd.DataFrame(summ).drop(columns=["winners"]).round(3).to_string(index=False))
    print()
    print(pd.DataFrame(ext_rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
