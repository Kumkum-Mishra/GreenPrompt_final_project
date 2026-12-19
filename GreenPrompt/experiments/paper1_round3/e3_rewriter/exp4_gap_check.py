"""E3 step 7: why Experiment 3 reported 26.93% token reduction for FLAN-T5 and Experiment 4 reported 13.30% / 16.35%.

Uses only logged outputs from rounds 1-2 (no new runs). Both experiments used the same 200 prompts.
Checks: (1) same prompts and same token counts; (2) how often the deployed pipeline returned a longer
prompt than FLAN-T5's top beam (candidate ranking); (3) how often constraint suffixes appear.
Run locally from the repo root: python experiments/paper1_round3/e3_rewriter/exp4_gap_check.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E3 = ROOT / "revision_2/share_round3_for_friend/outputs/data/verified_exp03_per_prompt.csv"
E4 = ROOT / "experiments/earlier_rounds/paper1_carbon_optimization/04_before_vs_after/results/before_after_n200/data/per_prompt_results.csv"
OUT = ROOT / "experiments/paper1_round3/runs_gpu/e3/exp4_gap_check.json"
SUFFIX = re.compile(r"No preamble|No fluff|at most \d+ words|bullet|Respond in|Return code only|Answer directly|"
                    r"short table|under \d+ words", re.I)


def main() -> None:
    e3 = pd.read_csv(E3)
    e4 = pd.read_csv(E4)
    t = e3[e3.method == "transformer"]
    m = t.merge(e4, on="original_prompt", suffixes=("_e3", "_e4"))
    res = {
        "n_exp3_flant5": int(len(t)),
        "n_exp4": int(len(e4)),
        "n_shared_prompts": int(len(m)),
        "same_original_token_counts": float((m.original_tokens_e3 == m.original_tokens_e4).mean()),
        "exp3_flant5_mean_per_prompt_pct": round(float(t.compression_percent.mean()), 2),
        "exp3_flant5_pooled_pct": round(float(100 * (1 - t.optimized_tokens.sum() / t.original_tokens.sum())), 2),
        "exp4_pipeline_mean_per_prompt_pct": round(float(e4.token_reduction_pct.mean()), 2),
        "exp4_pipeline_pooled_pct": round(float(100 * (1 - e4.optimized_tokens.sum() / e4.original_tokens.sum())), 2),
        "same_output_text": round(float((m.optimized_prompt_e3.str.strip() == m.optimized_prompt_e4.str.strip()).mean()), 3),
        "pipeline_output_longer_than_top_beam": int((m.optimized_tokens_e4 > m.optimized_tokens_e3).sum()),
        "pipeline_output_shorter_than_top_beam": int((m.optimized_tokens_e4 < m.optimized_tokens_e3).sum()),
        "constraint_suffix_in_pipeline_outputs": int(e4.optimized_prompt.str.contains(SUFFIX).sum()),
        "constraint_suffix_in_originals": int(e4.original_prompt.str.contains(SUFFIX).sum()),
        "constraint_suffix_in_flant5_outputs": int(t.optimized_prompt.str.contains(SUFFIX).sum()),
    }
    OUT.write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
