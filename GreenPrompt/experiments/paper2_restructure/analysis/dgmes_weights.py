"""Freeze the production DGMES weights for every benchmark prompt (prompt-only; computed before any GPU data).

Uses the unchanged production code: analyzer.PromptAnalyzer (task type, token count) ->
recommendation.feature_extractor -> priority_engine -> weight_normalizer.
Output: analysis/dgmes_weights.csv  (item, task, analyzer_task_type, input_tokens, w_speed, w_latency, w_context, w_cost)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from analyzer.analyzer import PromptAnalyzer  # noqa: E402
from analyzer.tokenizer import count_tokens  # noqa: E402
from recommendation.feature_extractor import extract_prompt_features  # noqa: E402
from recommendation.priority_engine import compute_priorities  # noqa: E402
from recommendation.weight_normalizer import normalize_weights  # noqa: E402


def main() -> None:
    items = pd.read_csv(HERE.parent / "gpu" / "items" / "items.csv")
    an = PromptAnalyzer()
    rows = []
    for r in items.itertuples():
        res = an.analyze(r.prompt)
        tt = res.analysis.task_type if getattr(res, "success", False) else "General"
        f = extract_prompt_features(prompt=r.prompt, task_type=tt, input_tokens=count_tokens(r.prompt))
        w = normalize_weights(compute_priorities(f))
        rows.append({"item": r.item, "task": r.task, "analyzer_task_type": tt, "input_tokens": f.input_tokens,
                     "expected_output_tokens": f.expected_output_tokens, "w_speed": w.speed, "w_latency": w.latency,
                     "w_context": w.context, "w_cost": w.cost_efficiency})
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "dgmes_weights.csv", index=False)
    print(out.groupby("task")[["w_speed", "w_latency", "w_context", "w_cost"]].mean().round(3).to_string())
    print(out.groupby(["task", "analyzer_task_type"]).size().to_string())


if __name__ == "__main__":
    main()
