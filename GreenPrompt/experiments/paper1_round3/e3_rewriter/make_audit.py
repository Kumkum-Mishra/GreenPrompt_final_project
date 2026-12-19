"""E3 step 8: blinded two-rater audit of guarded rewrites (v1_old, v2, v2_base).

50 prompts (20 T1 held-out, 15 T2a unseen corpus, 15 T3 task prompts; seed 42), drawn from prompts where
at least one model's guarded output differs from the original. One row per (prompt, model) whose guarded
output differs from the original; rows shuffled; model identity only in audit_key.csv.

Each rater answers per row, without discussing:
  meaning_preserved   Y if the rewrite asks for exactly the same thing
  requirement_lost    Y if any requirement, constraint, number, name or example was dropped or changed
  content_added       Y if anything was added that the original did not ask for
Run:   python make_audit.py ../runs_gpu/e3          -> audit_sheet_rater1.csv, audit_sheet_rater2.csv, audit_key.csv
Score: python make_audit.py ../runs_gpu/e3 --score  -> audit_results.csv (per model rates, Cohen's kappa)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(sys.argv[1] if len(sys.argv) > 1 else "../runs_gpu/e3")
SEED = 42
QS = ["meaning_preserved", "requirement_lost", "content_added"]
MODELS = ["v1_old", "v2", "v2_base"]


def build() -> None:
    R = pd.read_csv(D / "eval_items_guarded.csv", low_memory=False)
    R = R[(R.decoding == "common") & R.model.isin(MODELS)].copy()
    R["final"] = np.where(R.accepted, R.out, R.text)
    R["changed"] = R.final.str.strip() != R.text.str.strip()
    any_changed = R.groupby("id").changed.any()
    pick = []
    for prefix, k in [("T1_test", 20), ("T2a_awesome", 15), ("T3", 15)]:
        ids = R[R.tier.str.startswith(prefix) & R.id.map(any_changed)].id.drop_duplicates()
        pick += ids.sample(min(k, len(ids)), random_state=SEED).tolist()
    A = R[R.id.isin(pick) & R.changed][["id", "tier", "model", "text", "final"]]
    A = A.sample(frac=1, random_state=SEED).reset_index(drop=True)
    A["item"] = [f"A{i:03d}" for i in range(len(A))]
    A[["item", "id", "tier", "model"]].to_csv(D / "audit_key.csv", index=False)
    sheet = A[["item", "text", "final"]].rename(columns={"text": "original", "final": "rewrite"})
    for q in QS:
        sheet[q + "_Y_N"] = ""
    sheet["notes"] = ""
    for r in (1, 2):
        sheet.to_csv(D / f"audit_sheet_rater{r}.csv", index=False)
    print(f"{len(pick)} prompts, {len(A)} rows to rate;", A.model.value_counts().to_dict())


def yn(x: pd.Series) -> pd.Series:
    return x.astype(str).str.strip().str.upper().str[:1]


def kappa(a: pd.Series, b: pd.Series) -> float:
    a, b = yn(a), yn(b)
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in ("Y", "N"))
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0


def score() -> None:
    key = pd.read_csv(D / "audit_key.csv")
    r1 = pd.read_csv(D / "audit_sheet_rater1.csv")
    r2 = pd.read_csv(D / "audit_sheet_rater2.csv")
    cols = [q + "_Y_N" for q in QS]
    m = key.merge(r1[["item"] + cols], on="item").merge(r2[["item"] + cols], on="item", suffixes=("_r1", "_r2"))
    for q in QS:
        for r in ("r1", "r2"):
            m[f"{q}_{r}"] = yn(m[f"{q}_Y_N_{r}"])
        bad = ~m[f"{q}_r1"].isin(["Y", "N"]) | ~m[f"{q}_r2"].isin(["Y", "N"])
        if bad.any():
            print("unreadable answers:", q, m.loc[bad, "item"].tolist())
    m["tier_group"] = m.tier.str.replace(r"_(gold30|gsm8k|squad)$", "", regex=True)
    rows = []
    for q in QS:
        a, b = m[f"{q}_r1"], m[f"{q}_r2"]
        rows.append({"question": q, "group": "agreement_all_rows", "n": len(m),
                     "kappa": round(kappa(a, b), 3), "raw_agreement": round(float((a == b).mean()), 3)})
    for by in ("model", "tier_group"):
        for g, d in m.groupby(by):
            row = {"question": "rates", "group": f"{by}={g}", "n": len(d)}
            for q in QS:
                y1, y2 = d[f"{q}_r1"] == "Y", d[f"{q}_r2"] == "Y"
                row[f"{q}_r1"] = round(float(y1.mean()), 3)
                row[f"{q}_r2"] = round(float(y2.mean()), 3)
                row[f"{q}_both"] = round(float((y1 & y2).mean()), 3)
                row[f"{q}_either"] = round(float((y1 | y2).mean()), 3)
            rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(D / "audit_results.csv", index=False)
    m.to_csv(D / "audit_merged.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(out.to_string(index=False))


if __name__ == "__main__":
    score() if "--score" in sys.argv else build()
