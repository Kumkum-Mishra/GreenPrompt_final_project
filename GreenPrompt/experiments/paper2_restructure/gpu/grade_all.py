"""Grade every benchmark response (first request of each block) for every model in --runs. Run on the GPU instance
(MBPP code is executed). Writes <runs>/graded.csv with one row per (model, item, pass)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from grade import grade  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    root = Path(ap.parse_args().runs)
    items = pd.read_csv(HERE / "items" / "items.csv", dtype={"gold": str}).set_index("item")
    rows = []
    for f in sorted(root.glob("*/bench_blocks.csv")):
        b = pd.read_csv(f, keep_default_na=False)
        for r in b.to_dict("records"):
            g = grade(r["task"], str(r["response"]), items.loc[r["item"], "gold"])
            rows.append({"model": r["model"], "item": r["item"], "task": r["task"], "pass": r["pass"],
                         **{k: v for k, v in g.items() if k != "pred"}, "pred": str(g.get("pred", ""))[:300]})
        print(f.parent.name, len(b), flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(root / "graded.csv", index=False)
    print(out.groupby(["model", "task"]).correct.mean().unstack().round(3).to_string())


if __name__ == "__main__":
    main()
