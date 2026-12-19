"""Visualization for Experiment 01 — Prompt Style Test."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

# Ordered canonical styles (Zero-shot first as baseline)
STYLE_ORDER = [
    "Zero-shot",
    "One-shot",
    "Few-shot",
    "Chain of Thought",
    "Role Prompting",
    "Persona Prompting",
    "Tree of Thought",
    "ReAct",
    "Structured Prompt",
    "Other",
]

GREEN = "#2E7D32"
TEAL = "#00796B"
AMBER = "#F9A825"
SLATE = "#455A64"


def _style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "axes.titlesize": 13,
            "axes.labelsize": 11,
        }
    )


def _save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path.with_suffix(".png"), bbox_inches="tight")
    fig.savefig(path.with_suffix(".svg"), bbox_inches="tight")
    plt.close(fig)


def _ordered(summary: pd.DataFrame) -> pd.DataFrame:
    present = [s for s in STYLE_ORDER if s in set(summary["canonical_prompt_type"])]
    extra = [
        s
        for s in summary["canonical_prompt_type"].unique()
        if s not in present
    ]
    order = present + extra
    out = summary.set_index("canonical_prompt_type").loc[order].reset_index()
    return out


def plot_avg_tokens(summary: pd.DataFrame, out_path: Path) -> None:
    data = _ordered(summary)
    _style()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.bar(
        data["canonical_prompt_type"],
        data["avg_tokens"],
        color=GREEN,
        edgecolor="white",
    )
    ax.set_title("Prompt Style vs Average Token Count")
    ax.set_xlabel("Prompt Style")
    ax.set_ylabel("Average Tokens")
    ax.tick_params(axis="x", rotation=35)
    for bar, val in zip(bars, data["avg_tokens"]):
        ax.annotate(
            f"{val:.1f}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=8,
        )
    fig.tight_layout()
    _save(fig, out_path)


def plot_avg_gcs(summary: pd.DataFrame, out_path: Path) -> None:
    data = _ordered(summary)
    _style()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.bar(
        data["canonical_prompt_type"],
        data["avg_gcs"],
        color=TEAL,
        edgecolor="white",
    )
    ax.set_title("Prompt Style vs Average Green Carbon Score (GCS)")
    ax.set_xlabel("Prompt Style")
    ax.set_ylabel("Average GCS")
    ax.tick_params(axis="x", rotation=35)
    for bar, val in zip(bars, data["avg_gcs"]):
        ax.annotate(
            f"{val:.5f}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=7,
            rotation=0,
        )
    fig.tight_layout()
    _save(fig, out_path)


def plot_increase_vs_zero_shot(summary: pd.DataFrame, out_path: Path) -> None:
    data = _ordered(summary)
    data = data[data["canonical_prompt_type"] != "Zero-shot"].copy()
    _style()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = range(len(data))
    width = 0.38
    ax.bar(
        [i - width / 2 for i in x],
        data["token_increase_vs_zero_shot_pct"],
        width=width,
        label="Token increase %",
        color=AMBER,
        edgecolor="white",
    )
    ax.bar(
        [i + width / 2 for i in x],
        data["gcs_increase_vs_zero_shot_pct"],
        width=width,
        label="GCS increase %",
        color=SLATE,
        edgecolor="white",
    )
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(data["canonical_prompt_type"], rotation=35, ha="right")
    ax.set_title("Increase vs Zero-shot Baseline (%)")
    ax.set_ylabel("Increase (%)")
    ax.legend()
    fig.tight_layout()
    _save(fig, out_path)


def plot_token_distribution(per_prompt: pd.DataFrame, out_path: Path) -> None:
    order = [s for s in STYLE_ORDER if s in set(per_prompt["canonical_prompt_type"])]
    _style()
    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.boxplot(
        data=per_prompt,
        x="canonical_prompt_type",
        y="tokens_tiktoken",
        order=order,
        color="#A5D6A7",
        ax=ax,
    )
    ax.set_title("Token Count Distribution by Prompt Style")
    ax.set_xlabel("Prompt Style")
    ax.set_ylabel("Tokens (tiktoken)")
    ax.tick_params(axis="x", rotation=35)
    fig.tight_layout()
    _save(fig, out_path)


def plot_heatmap_style_task(per_prompt: pd.DataFrame, out_path: Path) -> None:
    pivot = (
        per_prompt.groupby(["canonical_prompt_type", "canonical_task_type"])["gcs"]
        .mean()
        .unstack(fill_value=0.0)
    )
    style_order = [s for s in STYLE_ORDER if s in pivot.index]
    pivot = pivot.loc[style_order]
    _style()
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.heatmap(pivot, annot=True, fmt=".5f", cmap="YlGn", ax=ax)
    ax.set_title("Average GCS by Prompt Style × Task Type")
    ax.set_xlabel("Task Type")
    ax.set_ylabel("Prompt Style")
    fig.tight_layout()
    _save(fig, out_path)


def generate_all_figures(
    summary: pd.DataFrame,
    per_prompt: pd.DataFrame,
    figures_dir: Path,
) -> list[Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    outputs = [
        figures_dir / "style_vs_avg_tokens",
        figures_dir / "style_vs_avg_gcs",
        figures_dir / "increase_vs_zero_shot",
        figures_dir / "token_distribution_boxplot",
        figures_dir / "gcs_heatmap_style_task",
    ]
    plot_avg_tokens(summary, outputs[0])
    plot_avg_gcs(summary, outputs[1])
    plot_increase_vs_zero_shot(summary, outputs[2])
    plot_token_distribution(per_prompt, outputs[3])
    plot_heatmap_style_task(per_prompt, outputs[4])
    return outputs
