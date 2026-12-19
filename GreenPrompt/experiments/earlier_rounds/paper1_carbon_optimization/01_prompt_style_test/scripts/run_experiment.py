"""Experiment 01 — Prompt Style Sustainability Test.

Loads prompts_dataset.csv, maps labels to carbon weights, recomputes tokens
with tiktoken, calculates GCS, aggregates by style, validates, and writes
tables / figures / FINAL_REPORT.md.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[2]
BACKEND_DIR = REPO_ROOT / "backend"

sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyzer.tokenizer import count_tokens  # noqa: E402
from carbon.calculator import calculate_green_carbon_score  # noqa: E402
from carbon.constants import SCALING_CONSTANT_K  # noqa: E402
from carbon.prompt_weights import get_prompt_weight  # noqa: E402
from carbon.task_weights import get_task_weight  # noqa: E402
from mappings import map_prompt_type, map_task_type  # noqa: E402
from visualize import generate_all_figures  # noqa: E402


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_dataset_path(cfg: dict) -> Path:
    raw = Path(cfg["dataset"]["path"])
    if raw.is_absolute():
        return raw
    return (EXP_DIR / raw).resolve()


def hand_check_gcs(token_count: int, prompt_type: str, task_type: str) -> float:
    """Independent recalculation for validation (same formula as backend)."""
    wp = get_prompt_weight(prompt_type)
    wt = get_task_weight(task_type)
    return round(token_count * wp * wt * SCALING_CONSTANT_K, 6)


def run(config_path: Path | None = None) -> Path:
    config_path = config_path or (EXP_DIR / "config.yaml")
    cfg = load_config(config_path)
    run_id = cfg["output"]["run_id"]
    seed = int(cfg["experiment"]["seed"])

    out_root = EXP_DIR / cfg["output"]["dir"] / run_id
    tables_dir = out_root / "tables"
    figures_dir = out_root / "figures"
    data_dir = out_root / "data"
    for d in (tables_dir, figures_dir, data_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Also mirror into experiment-level folders for easy browsing
    mirror_tables = EXP_DIR / "tables"
    mirror_figures = EXP_DIR / "figures"
    mirror_data = EXP_DIR / "data"
    for d in (mirror_tables, mirror_figures, mirror_data):
        d.mkdir(parents=True, exist_ok=True)

    dataset_path = resolve_dataset_path(cfg)
    df = pd.read_csv(dataset_path)
    ds = cfg["dataset"]

    rows: list[dict] = []
    validation_mismatches = 0
    gcs_mismatches = 0

    for idx, row in df.iterrows():
        prompt = str(row[ds["prompt_column"]])
        raw_style = str(row[ds["prompt_type_column"]])
        raw_task = str(row[ds["task_type_column"]])
        dataset_tokens = int(row[ds["token_column"]])

        canonical_style = map_prompt_type(raw_style)
        canonical_task = map_task_type(raw_task)
        tokens = count_tokens(prompt)

        if tokens != dataset_tokens:
            validation_mismatches += 1

        wp = get_prompt_weight(canonical_style)
        wt = get_task_weight(canonical_task)
        gcs = calculate_green_carbon_score(tokens, wp, wt)
        gcs_hand = hand_check_gcs(tokens, canonical_style, canonical_task)
        if not math.isclose(gcs, gcs_hand, abs_tol=1e-12):
            gcs_mismatches += 1

        rows.append(
            {
                "prompt_id": f"P-{int(idx) + 1:04d}",
                "prompt": prompt,
                "raw_prompt_type": raw_style,
                "raw_task_type": raw_task,
                "canonical_prompt_type": canonical_style,
                "canonical_task_type": canonical_task,
                "tokens_dataset": dataset_tokens,
                "tokens_tiktoken": tokens,
                "token_match": tokens == dataset_tokens,
                "prompt_weight": wp,
                "task_weight": wt,
                "gcs": gcs,
                "gcs_hand_check": gcs_hand,
                "gcs_match": math.isclose(gcs, gcs_hand, abs_tol=1e-12),
            }
        )

    per_prompt = pd.DataFrame(rows)
    per_prompt_path = data_dir / "per_prompt_results.csv"
    per_prompt.to_csv(per_prompt_path, index=False)

    # Freeze a copy of the source dataset pointer metadata
    subset_meta = {
        "source": str(dataset_path),
        "n_prompts": int(len(per_prompt)),
        "seed": seed,
        "run_id": run_id,
    }
    with (data_dir / "dataset_meta.json").open("w", encoding="utf-8") as f:
        json.dump(subset_meta, f, indent=2)

    # --- Aggregate by style ---
    baseline = cfg["baseline_style"]
    grouped = (
        per_prompt.groupby("canonical_prompt_type", sort=False)
        .agg(
            samples=("prompt_id", "count"),
            avg_tokens=("tokens_tiktoken", "mean"),
            median_tokens=("tokens_tiktoken", "median"),
            std_tokens=("tokens_tiktoken", "std"),
            avg_gcs=("gcs", "mean"),
            median_gcs=("gcs", "median"),
            std_gcs=("gcs", "std"),
            avg_prompt_weight=("prompt_weight", "mean"),
        )
        .reset_index()
    )

    zero = grouped.loc[grouped["canonical_prompt_type"] == baseline]
    if zero.empty:
        raise RuntimeError(f"Baseline style '{baseline}' not found in results.")
    zero_tokens = float(zero["avg_tokens"].iloc[0])
    zero_gcs = float(zero["avg_gcs"].iloc[0])

    grouped["token_increase_vs_zero_shot_pct"] = (
        (grouped["avg_tokens"] - zero_tokens) / zero_tokens * 100.0
    )
    grouped["gcs_increase_vs_zero_shot_pct"] = (
        (grouped["avg_gcs"] - zero_gcs) / zero_gcs * 100.0
    )
    # Baseline row should be exactly 0
    grouped.loc[
        grouped["canonical_prompt_type"] == baseline,
        ["token_increase_vs_zero_shot_pct", "gcs_increase_vs_zero_shot_pct"],
    ] = 0.0

    # Round for readability
    for col in ("avg_tokens", "median_tokens", "std_tokens"):
        grouped[col] = grouped[col].round(3)
    for col in ("avg_gcs", "median_gcs", "std_gcs"):
        grouped[col] = grouped[col].round(8)
    grouped["avg_prompt_weight"] = grouped["avg_prompt_weight"].round(4)
    grouped["token_increase_vs_zero_shot_pct"] = grouped[
        "token_increase_vs_zero_shot_pct"
    ].round(2)
    grouped["gcs_increase_vs_zero_shot_pct"] = grouped[
        "gcs_increase_vs_zero_shot_pct"
    ].round(2)

    # Rank styles by avg GCS descending (highest carbon impact first)
    ranked = grouped.sort_values("avg_gcs", ascending=False).reset_index(drop=True)
    ranked["rank_by_avg_gcs"] = ranked.index + 1

    summary_path = tables_dir / "style_sustainability_summary.csv"
    ranked.to_csv(summary_path, index=False)

    # Task-type breakdown
    task_summary = (
        per_prompt.groupby("canonical_task_type")
        .agg(
            samples=("prompt_id", "count"),
            avg_tokens=("tokens_tiktoken", "mean"),
            avg_gcs=("gcs", "mean"),
        )
        .reset_index()
        .sort_values("avg_gcs", ascending=False)
    )
    task_summary["avg_tokens"] = task_summary["avg_tokens"].round(3)
    task_summary["avg_gcs"] = task_summary["avg_gcs"].round(8)
    task_path = tables_dir / "task_type_summary.csv"
    task_summary.to_csv(task_path, index=False)

    # Style × task mean GCS
    cross = (
        per_prompt.groupby(["canonical_prompt_type", "canonical_task_type"])["gcs"]
        .mean()
        .reset_index()
        .rename(columns={"gcs": "avg_gcs"})
    )
    cross["avg_gcs"] = cross["avg_gcs"].round(8)
    cross_path = tables_dir / "style_task_cross_avg_gcs.csv"
    cross.to_csv(cross_path, index=False)

    # --- Validation summary ---
    # Spot-check 5 hand calculations
    spot_checks = []
    for _, r in per_prompt.head(5).iterrows():
        spot_checks.append(
            {
                "prompt_id": r["prompt_id"],
                "tokens": int(r["tokens_tiktoken"]),
                "prompt_type": r["canonical_prompt_type"],
                "task_type": r["canonical_task_type"],
                "formula": (
                    f"{int(r['tokens_tiktoken'])} × {r['prompt_weight']} × "
                    f"{r['task_weight']} × {SCALING_CONSTANT_K}"
                ),
                "gcs": float(r["gcs"]),
                "hand_check": float(r["gcs_hand_check"]),
                "match": bool(r["gcs_match"]),
            }
        )

    # Expected pattern check: complex styles should tend toward higher GCS
    complex_styles = {
        "Chain of Thought",
        "Tree of Thought",
        "ReAct",
        "Few-shot",
    }
    simple_styles = {"Zero-shot", "One-shot"}
    complex_avg = float(
        ranked.loc[
            ranked["canonical_prompt_type"].isin(complex_styles), "avg_gcs"
        ].mean()
    )
    simple_avg = float(
        ranked.loc[
            ranked["canonical_prompt_type"].isin(simple_styles), "avg_gcs"
        ].mean()
    )
    pattern_holds = complex_avg > simple_avg

    validation = {
        "n_prompts": int(len(per_prompt)),
        "token_dataset_mismatches": int(validation_mismatches),
        "token_match_rate": round(
            1.0 - validation_mismatches / max(len(per_prompt), 1), 6
        ),
        "gcs_hand_check_mismatches": int(gcs_mismatches),
        "gcs_hand_check_pass": gcs_mismatches == 0,
        "spot_checks": spot_checks,
        "complex_styles_avg_gcs": round(complex_avg, 8),
        "simple_styles_avg_gcs": round(simple_avg, 8),
        "hypothesis_complex_gt_simple": pattern_holds,
        "baseline_style": baseline,
        "baseline_avg_tokens": round(zero_tokens, 3),
        "baseline_avg_gcs": round(zero_gcs, 8),
        "scaling_constant_k": SCALING_CONSTANT_K,
    }
    with (tables_dir / "validation.json").open("w", encoding="utf-8") as f:
        json.dump(validation, f, indent=2)

    # --- Figures ---
    generate_all_figures(ranked, per_prompt, figures_dir)

    # Snapshot config
    shutil.copy2(config_path, out_root / "config_snapshot.yaml")

    # --- Report ---
    report_path = out_root / "FINAL_REPORT.md"
    write_report(
        report_path=report_path,
        cfg=cfg,
        ranked=ranked,
        task_summary=task_summary,
        validation=validation,
        out_root=out_root,
    )

    # Mirror latest outputs to experiment root folders
    for src in tables_dir.glob("*"):
        shutil.copy2(src, mirror_tables / src.name)
    for src in figures_dir.glob("*"):
        shutil.copy2(src, mirror_figures / src.name)
    for src in data_dir.glob("*"):
        shutil.copy2(src, mirror_data / src.name)
    (EXP_DIR / "results").mkdir(parents=True, exist_ok=True)
    shutil.copy2(report_path, EXP_DIR / "results" / "FINAL_REPORT.md")

    # RUN.md
    run_md = out_root / "RUN.md"
    run_md.write_text(
        f"# Run metadata\n\n"
        f"- run_id: `{run_id}`\n"
        f"- generated: {datetime.now(timezone.utc).isoformat()}\n"
        f"- n_prompts: {len(per_prompt)}\n"
        f"- gcs_hand_check_pass: {validation['gcs_hand_check_pass']}\n"
        f"- hypothesis_complex_gt_simple: {pattern_holds}\n",
        encoding="utf-8",
    )
    shutil.copy2(run_md, EXP_DIR / "results" / "RUN.md")

    print(f"Experiment 01 complete → {out_root}")
    print(f"GCS validation pass: {validation['gcs_hand_check_pass']}")
    print(f"Complex > simple GCS: {pattern_holds}")
    return out_root


def write_report(
    report_path: Path,
    cfg: dict,
    ranked: pd.DataFrame,
    task_summary: pd.DataFrame,
    validation: dict,
    out_root: Path,
) -> None:
    lines: list[str] = []
    lines.append("# Prompt Style Sustainability Report")
    lines.append("")
    lines.append(f"**Run ID:** `{cfg['output']['run_id']}`  ")
    lines.append(
        f"**Generated:** {datetime.now(timezone.utc).isoformat()}  "
    )
    lines.append(f"**Experiment:** {cfg['experiment']['name']}")
    lines.append("")
    lines.append("## 1. Objective")
    lines.append("")
    lines.append(
        "Measure how different prompt engineering styles affect token usage "
        "and Green Carbon Score (GCS)."
    )
    lines.append("")
    lines.append("## 2. Method")
    lines.append("")
    lines.append("- Dataset: `prompts_dataset.csv` (1000 prompts)")
    lines.append("- Tokens: recomputed with tiktoken `cl100k_base`")
    lines.append(
        "- GCS formula: `GCS = tokens × prompt_weight × task_weight × 0.00001`"
    )
    lines.append(
        "- Prompt/task labels mapped from dataset strings to carbon weight keys"
    )
    lines.append("- Baseline for increase %: **Zero-shot**")
    lines.append("")
    lines.append("## 3. Validation")
    lines.append("")
    lines.append(
        f"- Prompts scored: **{validation['n_prompts']}**"
    )
    lines.append(
        f"- Token match vs dataset column: "
        f"**{validation['token_match_rate'] * 100:.2f}%** "
        f"({validation['token_dataset_mismatches']} mismatches)"
    )
    lines.append(
        f"- Independent GCS hand-check mismatches: "
        f"**{validation['gcs_hand_check_mismatches']}** "
        f"(pass={validation['gcs_hand_check_pass']})"
    )
    lines.append(
        f"- Hypothesis (complex styles avg GCS > simple): "
        f"**{validation['hypothesis_complex_gt_simple']}** "
        f"(complex={validation['complex_styles_avg_gcs']}, "
        f"simple={validation['simple_styles_avg_gcs']})"
    )
    lines.append("")
    lines.append("### Spot-check formulas (first 5 rows)")
    lines.append("")
    lines.append("| ID | Tokens | Type | Task | Formula | GCS | Match |")
    lines.append("|----|--------|------|------|---------|-----|-------|")
    for s in validation["spot_checks"]:
        lines.append(
            f"| {s['prompt_id']} | {s['tokens']} | {s['prompt_type']} | "
            f"{s['task_type']} | `{s['formula']}` | {s['gcs']} | {s['match']} |"
        )
    lines.append("")
    lines.append("## 4. Results by Prompt Style")
    lines.append("")
    lines.append(
        "| Rank | Style | N | Avg Tokens | Avg GCS | Token ↑ vs Zero-shot % | GCS ↑ vs Zero-shot % |"
    )
    lines.append(
        "|------|-------|---|------------|---------|------------------------|----------------------|"
    )
    for _, r in ranked.iterrows():
        lines.append(
            f"| {int(r['rank_by_avg_gcs'])} | {r['canonical_prompt_type']} | "
            f"{int(r['samples'])} | {r['avg_tokens']:.2f} | {r['avg_gcs']:.6f} | "
            f"{r['token_increase_vs_zero_shot_pct']:.1f} | "
            f"{r['gcs_increase_vs_zero_shot_pct']:.1f} |"
        )
    lines.append("")
    lines.append("## 5. Results by Task Type")
    lines.append("")
    lines.append("| Task | N | Avg Tokens | Avg GCS |")
    lines.append("|------|---|------------|---------|")
    for _, r in task_summary.iterrows():
        lines.append(
            f"| {r['canonical_task_type']} | {int(r['samples'])} | "
            f"{r['avg_tokens']:.2f} | {r['avg_gcs']:.6f} |"
        )
    lines.append("")
    lines.append("## 6. Verdict (simple)")
    lines.append("")
    top = ranked.iloc[0]
    bottom = ranked.loc[ranked["canonical_prompt_type"] == "Zero-shot"].iloc[0]
    lines.append(
        f"- Highest average GCS style: **{top['canonical_prompt_type']}** "
        f"(avg GCS={top['avg_gcs']:.6f}, avg tokens={top['avg_tokens']:.1f})"
    )
    lines.append(
        f"- Zero-shot baseline: avg GCS={bottom['avg_gcs']:.6f}, "
        f"avg tokens={bottom['avg_tokens']:.1f}"
    )
    if validation["hypothesis_complex_gt_simple"]:
        lines.append(
            "- Finding: more complex styles (CoT / ToT / ReAct / Few-shot) "
            "have **higher average GCS** than simple styles (Zero-shot / One-shot)."
        )
    else:
        lines.append(
            "- Finding: complex styles did **not** clearly exceed simple styles "
            "on average GCS in this aggregate (inspect per-style table)."
        )
    lines.append(
        "- Note: GCS is a **relative index**, not measured laboratory CO₂."
    )
    lines.append(
        "- Note: increase % is aggregate (same style group means), not "
        "matched same-intent pairs."
    )
    lines.append("")
    lines.append("## 7. Figures")
    lines.append("")
    lines.append("- `figures/style_vs_avg_tokens.png`")
    lines.append("- `figures/style_vs_avg_gcs.png`")
    lines.append("- `figures/increase_vs_zero_shot.png`")
    lines.append("- `figures/token_distribution_boxplot.png`")
    lines.append("- `figures/gcs_heatmap_style_task.png`")
    lines.append("")
    lines.append("## 8. Files")
    lines.append("")
    lines.append(f"- Output root: `{out_root}`")
    lines.append("- `data/per_prompt_results.csv`")
    lines.append("- `tables/style_sustainability_summary.csv`")
    lines.append("- `tables/task_type_summary.csv`")
    lines.append("- `tables/style_task_cross_avg_gcs.csv`")
    lines.append("- `tables/validation.json`")
    lines.append("- `FINAL_REPORT.md`")
    lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
