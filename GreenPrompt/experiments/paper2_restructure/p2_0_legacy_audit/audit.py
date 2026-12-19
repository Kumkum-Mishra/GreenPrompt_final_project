"""P2-0: audit of the legacy (Yupp) model catalogue and the old Paper 2 experiments 06-09.

No GPU, no network. Reads model_data.csv and the old experiment outputs, writes tables to ./out/.
Usage (from repo root): .venv/bin/python experiments/paper2_restructure/p2_0_legacy_audit/audit.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
CSV = ROOT / "model_data.csv"
OLD = ROOT / "experiments" / "earlier_rounds" / "paper2_model_recommendation"
sys.path.insert(0, str(ROOT / "backend"))

CATS = ["text", "coding", "vision", "image", "search"]
CRIT = ["speed", "latency", "context", "cost_efficiency"]
summary: dict = {}


# ---------------------------------------------------------------- parsing (independent re-implementation)
def num(s):
    if pd.isna(s):
        return np.nan
    s = str(s).strip()
    if s.lower() == "null" or not s:
        return np.nan
    s2 = s.replace("$", "").replace(",", "").upper()
    import re
    m = re.match(r"\s*([\d.]+)\s*([KMB])?", s2) if s2[:1].isdigit() else re.search(r"([\d.]+)", s2)
    if not m:
        return np.nan
    v = float(m.group(1))
    suf = m.group(2) if m.lastindex and m.lastindex >= 2 else None
    return v * {"K": 1e3, "M": 1e6, "B": 1e9}.get(suf, 1)


raw = pd.read_csv(CSV, dtype=str)
summary["catalogue_sha256"] = hashlib.sha256(CSV.read_bytes()).hexdigest()
summary["rows"] = len(raw)
df = pd.DataFrame({
    "model": raw.full_name_of_model.str.strip(),
    "category": raw.category.str.strip().str.lower(),
    "speed": raw.speed.map(num),
    "latency": raw.latency.map(num),
    "context": raw.context.map(num),
    "input_cost": raw.input_cost.map(num),
    "output_cost": raw.output_cost.map(num),
})
METRICS = ["speed", "latency", "context", "input_cost", "output_cost"]


def minmax(x: pd.Series, lower_better=False) -> pd.Series:
    """Production rule: min-max over present values, 2 dp, missing -> 50, constant -> 100."""
    pres = x.dropna()
    if pres.empty:
        return pd.Series(50.0, index=x.index)
    lo, hi = pres.min(), pres.max()
    if hi == lo:
        out = pd.Series(100.0, index=x.index)
    else:
        out = (100 * ((hi - x) if lower_better else (x - lo)) / (hi - lo)).map(
            lambda v: v if pd.isna(v) else round(float(v), 2))
    return out.fillna(50.0)


def score(pool: pd.DataFrame, transform=None, norm="minmax") -> pd.DataFrame:
    p = pool.copy()
    cols = {}
    for c in METRICS:
        x = p[c].astype(float)
        if transform is not None and c in transform:
            x = transform[c](x)
        lb = c in ("latency", "input_cost", "output_cost")
        if norm == "minmax":
            cols[c] = minmax(x, lower_better=False if c != "latency" else True)
        elif norm == "rank":  # percentile rank, 0-100, higher better (cost inverted below like production)
            r = x.rank(pct=True, ascending=not (c == "latency"))
            cols[c] = (100 * (r - r.min()) / (r.max() - r.min())).fillna(50.0) if r.notna().any() else 50.0
        _ = lb
    p["n_speed"], p["n_latency"], p["n_context"] = cols["speed"], cols["latency"], cols["context"]
    p["cost_efficiency"] = [round(100 - (a + b) / 2, 1) for a, b in zip(cols["input_cost"], cols["output_cost"])]
    p["gmes"] = [round((a + b + c + d) / 4, 2) for a, b, c, d in
                 zip(p.n_speed, p.n_latency, p.n_context, p.cost_efficiency)]
    # production tie-break: score desc, cost_eff desc, speed desc, context desc, name asc
    p = p.sort_values(["gmes", "cost_efficiency", "n_speed", "n_context", "model"],
                      ascending=[False, False, False, False, True]).reset_index(drop=True)
    p["rank"] = np.arange(1, len(p) + 1)
    return p


pools = {c: df[df.category == c].reset_index(drop=True) for c in CATS}
pools["math"] = pools["coding"]  # production fallback

# ---------------------------------------------------------------- A. reproduction check against production code
from recommendation import dataset_loader as dl  # noqa: E402

repro = []
for c, label in [("text", "Text"), ("coding", "Coding"), ("vision", "Vision"), ("image", "Image"),
                 ("search", "Search"), ("math", "Math")]:
    mine = score(pools[c])
    try:
        dl.clear_dataset_cache()
        prod = dl.load_models_for_category(label, dataset_path=CSV)
        prod_df = pd.DataFrame([m.__dict__ for m in prod])
        merged = mine.merge(prod_df[["model", "gmes"]], on="model", suffixes=("", "_prod"))
        maxdiff = float((merged.gmes - merged.gmes_prod).abs().max())
        n_prod = len(prod_df)
    except Exception as e:  # noqa: BLE001
        maxdiff, n_prod = f"error: {e}", None
    repro.append({"pool": c, "n_mine": len(mine), "n_production": n_prod, "max_abs_gmes_diff": maxdiff,
                  "top1": mine.model[0], "top1_gmes": mine.gmes[0], "mean": round(mine.gmes.mean(), 2),
                  "median": round(mine.gmes.median(), 2), "max": mine.gmes.max(), "min": mine.gmes.min()})
repro = pd.DataFrame(repro)
repro.to_csv(OUT / "A_reproduction.csv", index=False)
summary["A_reproduction"] = repro.to_dict("records")

# ---------------------------------------------------------------- B. duplication across categories
key = lambda d: set(zip(d.model, *[d[m].round(6).astype(str) for m in METRICS]))  # noqa: E731
dup = []
for a, b in combinations(["text", "coding", "vision", "search", "image"], 2):
    na, nb = set(pools[a].model), set(pools[b].model)
    shared = na & nb
    ident = key(pools[a]) & key(pools[b])
    dup.append({"pair": f"{a}-{b}", "n_a": len(na), "n_b": len(nb), "shared_names": len(shared),
                "shared_identical_rows": len(ident)})
dup = pd.DataFrame(dup)
dup.to_csv(OUT / "B_duplication.csv", index=False)
uniq_names = set(df.model)
uniq_rows = key(df)
summary["B_unique_model_names"] = len(uniq_names)
summary["B_unique_rows"] = len(uniq_rows)
summary["B_scored_rows_incl_math"] = sum(len(pools[c]) for c in CATS) + len(pools["math"])
summary["B_duplication"] = dup.to_dict("records")

# ---------------------------------------------------------------- C. missing values and zero prices
miss = df.groupby("category")[METRICS].apply(lambda g: g.isna().sum()).reset_index()
miss["rows"] = df.groupby("category").size().values
zero = df.groupby("category").apply(lambda g: pd.Series({
    "zero_input_and_output": int(((g.input_cost == 0) & (g.output_cost == 0)).sum()),
    "zero_output": int((g.output_cost == 0).sum())}), include_groups=False).reset_index()
miss = miss.merge(zero, on="category")
miss.to_csv(OUT / "C_missing_zero.csv", index=False)
summary["C_missing_zero"] = miss.to_dict("records")

# ---------------------------------------------------------------- D. effective weights under "equal" weights
eff = []
for c in CATS:
    s = score(pools[c])
    sd = {k: s["n_" + k].std() if k != "cost_efficiency" else s.cost_efficiency.std() for k in CRIT}
    tot = sum(sd.values())
    row = {"category": c}
    for k in CRIT:
        col = s["n_" + k] if k != "cost_efficiency" else s.cost_efficiency
        row[f"sd_{k}"] = round(sd[k], 1)
        row[f"effective_weight_{k}"] = round(sd[k] / tot, 3)
        row[f"spearman_gmes_{k}"] = round(spearmanr(s.gmes, col).statistic, 3)
    row["share_cost_eff_ge95"] = round((s.cost_efficiency >= 95).mean(), 3)
    row["share_context_le10"] = round((s.n_context <= 10).mean(), 3)
    eff.append(row)
eff = pd.DataFrame(eff)
eff.to_csv(OUT / "D_effective_weights.csv", index=False)
summary["D_effective_weights"] = eff.to_dict("records")

# extremes that set the min-max scales
ext = []
for c in ["text", "coding", "vision", "search"]:
    p = pools[c]
    for m in METRICS:
        x = p[m].dropna()
        ext.append({"category": c, "metric": m, "min": x.min(), "median": x.median(), "max": x.max(),
                    "max_model": p.loc[p[m].idxmax(), "model"], "max_over_median": round(x.max() / x.median(), 1)
                    if x.median() else None})
pd.DataFrame(ext).to_csv(OUT / "D_scale_extremes.csv", index=False)


# ---------------------------------------------------------------- E. outlier / normalisation sensitivity
def compare(base: pd.DataFrame, alt: pd.DataFrame) -> dict:
    m = base[["model", "rank"]].merge(alt[["model", "rank"]], on="model", suffixes=("_b", "_a"))
    t5b, t5a = set(base.model[:5]), set(alt.model[:5])
    return {"top1_base": base.model[0], "top1_alt": alt.model[0], "top1_changed": base.model[0] != alt.model[0],
            "top5_shared": len(t5b & t5a), "spearman": round(spearmanr(m.rank_b, m.rank_a).statistic, 3),
            "kendall": round(kendalltau(m.rank_b, m.rank_a).statistic, 3)}


log = {k: (lambda x: np.log10(x.clip(lower=1e-3))) for k in ["speed", "context", "input_cost", "output_cost"]}
log["latency"] = lambda x: np.log10(x.clip(lower=1e-3))
variants = []
for c in ["text", "coding", "vision", "search"]:
    base = score(pools[c])
    p = pools[c]
    q99 = p.output_cost.quantile(0.99)
    alts = {
        "drop_o1_pro": score(p[~p.model.str.contains("o1-pro", case=False)]),
        "drop_top1pct_price": score(p[(p.output_cost <= q99) | p.output_cost.isna()]),
        "drop_2M_context": score(p[~(p.context >= 2e6)]),
        "log_then_minmax": score(p, transform=log),
        "percentile_rank": score(p, norm="rank"),
    }
    for name, alt in alts.items():
        r = {"category": c, "variant": name, "n": len(alt)}
        r.update(compare(base, alt))
        variants.append(r)
variants = pd.DataFrame(variants)
variants.to_csv(OUT / "E_normalisation_sensitivity.csv", index=False)
summary["E_normalisation_sensitivity"] = variants.to_dict("records")


# ---------------------------------------------------------------- F. rank reversal when one model is removed
def reversal(pool: pd.DataFrame) -> dict:
    base = score(pool)
    order = {m: i for i, m in enumerate(base.model)}
    flips, cases, top1_flip = [], 0, 0
    for drop in base.model:
        alt = score(pool[pool.model != drop])
        a = alt.model.map(order).to_numpy()  # base positions in the new order
        n = len(a)
        inv = int(sum((a[i] > a[i + 1:]).sum() for i in range(n)))  # pairs whose relative order flipped
        flips.append(inv / (n * (n - 1) / 2))
        rem = base.model[base.model != drop].iloc[0]
        top1_flip += int(alt.model[0] != rem)
        cases += 1
    flips = np.array(flips)
    return {"n_models": len(base), "removals": cases, "share_removals_with_any_flip": round((flips > 0).mean(), 3),
            "mean_pair_flip_rate": round(flips.mean(), 5), "max_pair_flip_rate": round(flips.max(), 4),
            "removals_changing_top1_of_rest": top1_flip}


rev = []
for c in ["text", "coding", "vision", "search"]:
    r = {"category": c}
    r.update(reversal(pools[c]))
    rev.append(r)
rev = pd.DataFrame(rev)
rev.to_csv(OUT / "F_rank_reversal.csv", index=False)
summary["F_rank_reversal"] = rev.to_dict("records")

# ---------------------------------------------------------------- G. Table 5.2 vs Figure 5.2
t07 = OLD / "07_selection_rules_comparison" / "tables"
g = {"prompt_level (Table 5.2)": pd.read_csv(t07 / "prompt_level_summary.csv"),
     "category_level (Figure 5.2)": pd.read_csv(t07 / "category_level_summary.csv")}
rows = []
for lvl, d in g.items():
    for _, r in d.iterrows():
        rows.append({"level": lvl, "rule": r.rule_label, "mean_gmes": round(r.mean_gmes, 2),
                     "mean_cost_eff": round(r.mean_cost_efficiency, 1), "mean_speed": round(r.mean_speed, 1),
                     "mean_latency": round(r.mean_latency, 1), "mean_context": round(r.mean_context, 1)})
pd.DataFrame(rows).to_csv(OUT / "G_table52_vs_fig52.csv", index=False)
summary["G_table_vs_figure"] = rows

# ---------------------------------------------------------------- H. selection rules on de-duplicated pools
# The old Exp 07 baselines break ties with GMES; here we also report pure single-criterion picks.
uniq = df[df.category.isin(["text", "coding", "vision"])].drop_duplicates(subset=["model"] + METRICS)
summary["H_unique_text_coding_vision_models"] = int(len(uniq))
u = score(uniq.reset_index(drop=True))
summary["H_union_pool_top5"] = u.model[:5].tolist()

(OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
print(json.dumps({k: v for k, v in summary.items() if not isinstance(v, list)}, indent=2, default=str))
print(repro.to_string(index=False))
print(dup.to_string(index=False))
print(miss.to_string(index=False))
print(eff.to_string(index=False))
print(variants.to_string(index=False))
print(rev.to_string(index=False))
