"""P2-2: weight, normalisation and method robustness of multi-criteria LLM rankings.

Datasets: legacy (Yupp) Text / Vision / Search pools with the GMES criteria; the public OpenRouter snapshot
(price in, price out, context) for all priced text models and for the open-weight subset.
Usage (from repo root): .venv/bin/python experiments/paper2_restructure/p2_2_robustness/run_p2_2.py
"""
from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mcdm  # noqa: E402

ROOT = HERE.parents[2]
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
N_SMAA = 10_000

# ------------------------------------------------------------------ datasets
import contextlib  # noqa: E402
import io  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    legacy = runpy.run_path(str(ROOT / "experiments/paper2_restructure/p2_0_legacy_audit/audit.py"))
DATASETS = {}
for cat in ["text", "vision", "search"]:
    p = legacy["pools"][cat].copy()
    p["price_blend"] = (p.input_cost + p.output_cost) / 2
    p = p.sort_values("model").reset_index(drop=True)
    gm = legacy["score"](p).set_index("model").loc[p.model]  # production GMES columns, aligned
    DATASETS[f"legacy_{cat}"] = {
        "names": p.model.tolist(),
        "X": p[["speed", "latency", "context", "price_blend"]].to_numpy(float),
        "benefit": np.array([True, False, True, False]),
        "criteria": ["speed", "latency", "context", "price"],
        # production GMES = SAW over these four 0..100 columns
        "Z_gmes": gm[["n_speed", "n_latency", "n_context", "cost_efficiency"]].to_numpy(float) / 100,
    }

snap = sorted((ROOT / "experiments/paper2_restructure/p2_1_catalogue/snapshots").iterdir())[-1]
cat = pd.read_csv(snap / "catalogue.csv")
base = cat[(~cat.id.str.contains(":")) & (cat.price_in_per_M > 0) & (cat.price_out_per_M > 0)
           & cat.context_length.notna()].sort_values("id").reset_index(drop=True)
for name, d in {"openrouter_all": base, "openrouter_open": base[base.open_weight == True]}.items():  # noqa: E712
    d = d.reset_index(drop=True)
    DATASETS[name] = {
        "names": d.id.tolist(),
        "X": d[["price_in_per_M", "price_out_per_M", "context_length"]].to_numpy(float),
        "benefit": np.array([False, False, True]),
        "criteria": ["price_in", "price_out", "context"],
        "Z_gmes": None,
    }


def methods(ds):
    X, b = ds["X"], ds["benefit"]
    fns = {
        "SAW-minmax": lambda W, X=X, b=b: mcdm.saw(X, b, W, "minmax"),
        "SAW-log": lambda W, X=X, b=b: mcdm.saw(X, b, W, "logminmax"),
        "SAW-rank": lambda W, X=X, b=b: mcdm.saw(X, b, W, "rank"),
        "TOPSIS": lambda W, X=X, b=b: mcdm.topsis(X, b, W),
        "VIKOR": lambda W, X=X, b=b: mcdm.vikor(X, b, W),
    }
    if ds["Z_gmes"] is not None:
        Z = ds["Z_gmes"]
        fns = {"GMES (production)": lambda W, Z=Z: np.atleast_2d(W) @ Z.T, **fns}
    return fns


def subset(ds, keep):
    d = dict(ds)
    d["X"] = ds["X"][keep]
    d["names"] = [n for n, k in zip(ds["names"], keep) if k]
    d["Z_gmes"] = None if ds["Z_gmes"] is None else None  # production GMES re-normalises: use SAW-minmax instead
    return d


eq_rows, smaa_rows, stab_rows, rev_rows, agree_rows, acc_top = [], [], [], [], [], []
for dname, ds in DATASETS.items():
    m = len(ds["criteria"])
    w_eq = np.full(m, 1 / m)
    W = mcdm.dirichlet_weights(m, N_SMAA, seed=42)
    fns = methods(ds)
    ranks_eq = {}
    for mname, fn in fns.items():
        s = fn(w_eq[None, :])[0]
        order = np.argsort(-s, kind="stable")
        ranks_eq[mname] = np.argsort(order, kind="stable")
        top1 = ds["names"][order[0]]
        eq_rows.append({"dataset": dname, "n": len(ds["names"]), "method": mname, "top1": top1,
                        "top5": " | ".join(ds["names"][i] for i in order[:5])})
        # SMAA-2
        b, er = mcdm.smaa(fn, W)
        b1 = b[:, 0]
        top_b1 = np.argsort(-b1)[:5]
        smaa_rows.append({"dataset": dname, "method": mname,
                          "n_with_any_chance_top1": int((b1 > 0).sum()),
                          "n_with_b1_ge_5pct": int((b1 >= 0.05).sum()),
                          "equal_weight_top1": top1, "b1_of_equal_weight_top1": round(float(b1[order[0]]), 3),
                          "best_b1_model": ds["names"][top_b1[0]], "best_b1": round(float(b1[top_b1[0]]), 3),
                          "top5_b1": " | ".join(f"{ds['names'][i]} {b1[i]:.2f}" for i in top_b1)})
        for i in np.argsort(er)[:10]:
            acc_top.append({"dataset": dname, "method": mname, "model": ds["names"][i],
                            "expected_rank": round(float(er[i]), 1), "b1": round(float(b1[i]), 3),
                            "b_top5": round(float(b[i, :5].sum()), 3)})
        # weight-stability intervals for the identity of the top alternative
        for j, c in enumerate(ds["criteria"]):
            lo, hi = mcdm.stability_interval(fn, w_eq, j)
            stab_rows.append({"dataset": dname, "method": mname, "criterion": c, "base_weight": round(1 / m, 3),
                              "interval_lo": lo, "interval_hi": hi, "width": round(hi - lo, 3)})
        # rank reversal: remove one alternative at a time (equal weights)
        if mname == "GMES (production)":
            continue
        n = len(ds["names"])
        lead_changes, any_flip, max_flip = 0, 0, 0.0
        examples = []
        for k in range(n):
            keep = np.ones(n, bool)
            keep[k] = False
            sub = subset(ds, keep)
            s2 = methods(sub)[mname](w_eq[None, :])[0]
            o2 = np.argsort(-s2, kind="stable")
            idx = np.flatnonzero(keep)
            new_pos_in_base = ranks_eq[mname][idx][o2]  # base ranks in new order
            inv = sum(int((new_pos_in_base[i] > new_pos_in_base[i + 1:]).sum()) for i in range(len(o2)))
            frac = inv / (len(o2) * (len(o2) - 1) / 2)
            any_flip += inv > 0
            max_flip = max(max_flip, frac)
            rest_leader = [i for i in order if i != k][0]
            if idx[o2[0]] != rest_leader:
                lead_changes += 1
                examples.append(f"remove {ds['names'][k]} (rank {ranks_eq[mname][k] + 1}) -> "
                                f"{ds['names'][idx[o2[0]]]} replaces {ds['names'][rest_leader]}")
        rev_rows.append({"dataset": dname, "method": mname, "n": n, "share_removals_any_flip": round(any_flip / n, 3),
                         "max_share_pairs_flipped": round(max_flip, 4), "removals_changing_leader": lead_changes,
                         "examples": " ; ".join(examples[:3])})
    names = list(fns)
    for a in range(len(names)):
        for c in range(a + 1, len(names)):
            ra, rc = ranks_eq[names[a]], ranks_eq[names[c]]
            agree_rows.append({"dataset": dname, "method_a": names[a], "method_b": names[c],
                               "kendall_tau": round(kendalltau(ra, rc).statistic, 3),
                               "same_top1": bool(ra.argmin() == rc.argmin())})
    print("done", dname, flush=True)

for nm, rows in [("equal_weight_top", eq_rows), ("smaa", smaa_rows), ("stability_intervals", stab_rows),
                 ("rank_reversal", rev_rows), ("method_agreement", agree_rows), ("acceptability_top10", acc_top)]:
    pd.DataFrame(rows).to_csv(OUT / f"{nm}.csv", index=False)
meta = {"n_smaa_samples": N_SMAA, "weight_prior": "uniform on simplex (Dirichlet(1,...,1))", "seed": 42,
        "openrouter_snapshot": snap.name,
        "datasets": {k: {"n": len(v["names"]), "criteria": v["criteria"]} for k, v in DATASETS.items()}}
(OUT / "meta.json").write_text(json.dumps(meta, indent=2))
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 90)
print(pd.DataFrame(eq_rows)[["dataset", "n", "method", "top1"]].to_string(index=False))
print(pd.DataFrame(smaa_rows).drop(columns=["top5_b1"]).to_string(index=False))
print(pd.DataFrame(stab_rows).to_string(index=False))
print(pd.DataFrame(rev_rows).to_string(index=False))
print(pd.DataFrame(agree_rows).to_string(index=False))
