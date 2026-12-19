"""Figures 1-5 for Paper 2, generated from the frozen analysis outputs (outputs/p2/*.csv).

Run from experiments/paper2_restructure:  python3 writing/make_figures.py
Colours: validated categorical slots 1-2 (blue #257de0 = dense models, orange #f47230 = MoE models), each paired with
its own marker shape so identity never depends on colour alone. Ink #191919 / #666666, grid #e6e6e6.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures"
RES = HERE.parent / "outputs" / "p2"
OUT.mkdir(exist_ok=True)

BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
MOE = {"qwen3:30b-a3b-instruct-2507-q4_K_M", "gemma4:26b"}
plt.rcParams.update({
    "font.family": "Arial", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.titlesize": 8.5, "axes.titleweight": "bold",
    "savefig.dpi": 300, "legend.frameon": False,
})


def short(m: str) -> str:
    return "qwen3:30b-a3b" if m.startswith("qwen3:30b") else m


def style(m: str):
    return (ORANGE, "^") if m in MOE else (BLUE, "o")


def grid(ax, axis="both"):
    ax.grid(True, axis=axis, color=GRID, linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 1: study overview
def fig1():
    fig, ax = plt.subplots(figsize=(6.9, 1.9))
    ax.set_xlim(0, 101.5), ax.set_ylim(0, 30), ax.axis("off")
    steps = [("Catalogue", "price, context\n(OpenRouter)"), ("14 models", "3–32B, 2 MoE\none A100"),
             ("Meter", "GPU board\nenergy counter"), ("800 items", "GSM8K, MMLU,\nSQuAD, MBPP"),
             ("Measured", "J per correct\nanswer, accuracy"), ("Tests", "H1–H6\npreregistered")]
    w, gap, y0, h = 14.2, 2.8, 9, 15
    for i, (t, s) in enumerate(steps):
        x = 1 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", linewidth=0.8,
                                    edgecolor=BLUE if i < 5 else ORANGE, facecolor="white"))
        ax.text(x + w / 2, y0 + h - 4.2, t, ha="center", va="center", fontsize=7.6, fontweight="bold", color=INK)
        ax.text(x + w / 2, y0 + 5.2, s, ha="center", va="center", fontsize=6.6, color=INK2, linespacing=1.15)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + w + gap - 0.4, y0 + h / 2), xytext=(x + w + 0.4, y0 + h / 2),
                        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8, mutation_scale=7))
    ax.text(50, 3.2, "Questions: do catalogue scores, price and size pick the low-energy model?  "
                     "When does switching model save energy without losing accuracy?",
            ha="center", va="center", fontsize=6.8, color=INK2, style="italic")
    save(fig, "fig1_overview")


# ---------------------------------------------------------------- Figure 2: accuracy vs energy per correct answer
def fig2():
    d = pd.read_csv(RES / "p2_5_model_task.csv")
    p = d[d.task == "pooled"].sort_values("E_correct").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(4.6, 3.3))
    grid(ax)
    front, best = [], -1
    for _, r in p.iterrows():
        if r.accuracy > best:
            front.append(r), (best := r.accuracy)
    fx = [r.E_correct for r in front]
    fy = [r.accuracy for r in front]
    ax.step(fx + [1000], fy + [fy[-1]], where="post", color=INK2, lw=0.8, ls="--", zorder=1)
    for _, r in p.iterrows():
        c, mk = style(r.model)
        ax.scatter(r.E_correct, r.accuracy, s=34, color=c, marker=mk, edgecolor="white", linewidth=0.8, zorder=3)
    label = {"llama3.2:3b": (6, -9), "qwen3:30b-a3b-instruct-2507-q4_K_M": (5, 5), "gemma4:26b": (6, 3),
             "qwen3:32b": (-5, 4), "gemma3:27b": (2, -10), "granite4.2:8b": (5, -3), "ministral-3:3b": (5, 2),
             "mistral-nemo:12b": (5, -6), "phi4:14b": (5, -6), "mistral-small3.2:24b": (5, -3), "gemma3:12b": (-5, 3),
             "qwen3.5:9b": (5, -3), "llama3.1:8b": (-5, 3), "gemma3:4b": (5, -3)}
    for _, r in p.iterrows():
        if r.model in label:
            dx, dy = label[r.model]
            ax.annotate(short(r.model), (r.E_correct, r.accuracy), xytext=(dx, dy), textcoords="offset points",
                        fontsize=6.5, color=INK, ha="left" if dx >= 0 else "right")
    ax.set_xscale("log")
    ax.set_xticks([100, 200, 400, 800]), ax.set_xticklabels(["100", "200", "400", "800"])
    ax.set_xlim(90, 1100), ax.set_ylim(0.69, 0.91)
    ax.set_xlabel("Energy per correct answer (J, log scale)")
    ax.set_ylabel("Accuracy (pooled, 800 items)")
    ax.scatter([], [], color=BLUE, marker="o", s=30, label="Dense model")
    ax.scatter([], [], color=ORANGE, marker="^", s=30, label="Mixture-of-experts model")
    ax.plot([], [], color=INK2, lw=0.8, ls="--", label="Pareto front")
    ax.legend(loc="lower right", fontsize=6.8)
    save(fig, "fig2_pareto")


# ---------------------------------------------------------------- Figure 3: catalogue vs measured ranking
def fig3():
    a = pd.read_csv(RES / "p2_6_attributes.csv")
    e_rank = a.E_correct.rank()
    panels = [("Catalogue score (price, context)", a.catalogue_score), ("Measured composite (adds local speed, latency)",
                                                                        a.measured_composite)]
    fig, axs = plt.subplots(1, 2, figsize=(6.7, 3.0), sharey=True)
    for ax, (title, score) in zip(axs, panels):
        grid(ax)
        r = score.rank(ascending=False)
        tau = kendalltau(score, -a.E_correct)[0]
        ax.plot([1, 14], [1, 14], color=INK2, lw=0.7, ls=":", zorder=1)
        for m, x, y in zip(a.model, r, e_rank):
            c, mk = style(m)
            ax.scatter(x, y, s=30, color=c, marker=mk, edgecolor="white", linewidth=0.8, zorder=3)
        for m in ["llama3.2:3b", "qwen3.5:9b", "gemma4:26b", "gemma3:27b", "qwen3:30b-a3b-instruct-2507-q4_K_M"]:
            i = a.index[a.model == m][0]
            ax.annotate(short(m), (r[i], e_rank[i]), xytext=(5, -2), textcoords="offset points", fontsize=6.3,
                        color=INK)
        ax.set_title(f"{title}\nKendall τ = {tau:.2f}", loc="left", fontsize=7.6)
        ax.set_xlim(0.3, 14.7), ax.set_ylim(14.7, 0.3)
        ax.set_xticks([1, 4, 7, 10, 14]), ax.set_yticks([1, 4, 7, 10, 14])
        ax.set_xlabel("Rank by score (1 = best)")
    axs[0].set_ylabel("Rank by measured energy per\ncorrect answer (1 = lowest)")
    axs[0].scatter([], [], color=BLUE, marker="o", s=26, label="Dense")
    axs[0].scatter([], [], color=ORANGE, marker="^", s=26, label="MoE")
    axs[0].plot([], [], color=INK2, lw=0.7, ls=":", label="Perfect agreement")
    axs[0].legend(loc="lower left", fontsize=6.5)
    fig.tight_layout(w_pad=2)
    save(fig, "fig3_ranks")


# ---------------------------------------------------------------- Figure 4: c_d vs active parameters
def fig4():
    co = pd.read_csv(RES / "p2_4_coefficients.csv")
    at = pd.read_csv(RES / "p2_6_attributes.csv")[["model", "active_B", "total_B"]]
    d = co.merge(at, on="model")
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    grid(ax)
    for _, r in d.iterrows():
        c, mk = style(r.model)
        ax.errorbar(r.active_B, r.c_d, yerr=[[r.c_d - r.c_d_lo], [r.c_d_hi - r.c_d]], fmt="none", ecolor=c,
                    elinewidth=0.7, capsize=0, zorder=2)
        ax.scatter(r.active_B, r.c_d, s=32, color=c, marker=mk, edgecolor="white", linewidth=0.8, zorder=3)
        if r.model in MOE:
            ax.scatter(r.total_B, r.c_d, s=30, facecolor="white", edgecolor=ORANGE, marker="^", linewidth=0.9,
                       zorder=3)
            ax.annotate("", xy=(r.total_B - 0.6, r.c_d), xytext=(r.active_B + 0.8, r.c_d),
                        arrowprops=dict(arrowstyle="-", color=ORANGE, lw=0.6, ls=(0, (2, 2))))
            ax.annotate(short(r.model), (r.total_B, r.c_d), xytext=(5, -2), textcoords="offset points",
                        fontsize=6.3, color=INK)
    dense = d[~d.model.isin(MOE)]
    b = np.polyfit(dense.active_B, dense.c_d, 1)
    xs = np.array([0, 34])
    ax.plot(xs, b[1] + b[0] * xs, color=INK2, lw=0.7, ls="--", zorder=1)
    for m in ["qwen3:32b", "gemma3:27b", "mistral-small3.2:24b"]:
        r = d[d.model == m].iloc[0]
        ax.annotate(m, (r.active_B, r.c_d), xytext=(-5, 4), textcoords="offset points", fontsize=6.3, color=INK,
                    ha="right")
    ax.set_xlim(0, 34), ax.set_ylim(0, 6)
    ax.set_xlabel("Parameters (billions)")
    ax.set_ylabel("Energy per output token, c_d (J)")
    ax.scatter([], [], color=BLUE, marker="o", s=26, label="Dense (active = total)")
    ax.scatter([], [], color=ORANGE, marker="^", s=26, label="MoE, at active parameters")
    ax.scatter([], [], facecolor="white", edgecolor=ORANGE, marker="^", s=26, label="MoE, at total parameters")
    ax.plot([], [], color=INK2, lw=0.7, ls="--", label=f"Dense fit: {b[0]:.2f} J per B + {b[1]:.2f}")
    ax.legend(loc="upper left", fontsize=6.5)
    save(fig, "fig4_cd_params")


# ---------------------------------------------------------------- Figure 5: policies
def fig5():
    p = pd.read_csv(RES / "p2_7_policies.csv")
    names = {"always_small": "Always small (ministral-3:3b)", "dgmes": "DGMES (prompt keywords)",
             "task_smallest_adequate": "Task-aware smallest adequate", "catalogue_gmes": "Catalogue GMES (= always large)",
             "cascade_two_cheapest_exploratory": "Cascade, two cheapest (exploratory)",
             "cascade": "Cascade (preregistered)", "oracle": "Oracle (reference only)"}
    p = p[p.policy.isin(names)].copy()
    order = ["oracle", "dgmes", "always_small", "task_smallest_adequate", "catalogue_gmes",
             "cascade_two_cheapest_exploratory", "cascade"]
    p = p.set_index("policy").loc[order[::-1]].reset_index()
    y = np.arange(len(p))
    fig, axs = plt.subplots(1, 2, figsize=(6.7, 2.7), sharey=True, gridspec_kw={"width_ratios": [1.25, 1]})
    for ax in axs:
        grid(ax, "x")
    for i, r in p.iterrows():
        ref = r.policy == "oracle"
        fc = "white" if ref else BLUE
        axs[0].errorbar(100 * r.saving_vs_large, i, xerr=[[100 * (r.saving_vs_large - r.saving_lo)],
                                                          [100 * (r.saving_hi - r.saving_vs_large)]],
                        fmt="none", ecolor=BLUE, elinewidth=0.8, zorder=2)
        axs[0].scatter(100 * r.saving_vs_large, i, s=30, facecolor=fc, edgecolor=BLUE, linewidth=0.9, zorder=3)
        axs[1].errorbar(r.d_acc_pp, i, xerr=[[r.d_acc_pp - r.d_acc_lo], [r.d_acc_hi - r.d_acc_pp]], fmt="none",
                        ecolor=BLUE, elinewidth=0.8, zorder=2)
        axs[1].scatter(r.d_acc_pp, i, s=30, facecolor=fc, edgecolor=BLUE, linewidth=0.9, zorder=3)
    axs[0].axvline(0, color=INK2, lw=0.7)
    axs[1].axvline(0, color=INK2, lw=0.7)
    axs[1].axvline(-5, color=INK, lw=0.8, ls="--")
    axs[1].text(-5.6, 1.0, "accuracy guard\n(−5 pp)", ha="right", va="center", fontsize=6.3, color=INK)
    axs[0].set_yticks(y), axs[0].set_yticklabels([names[k] for k in p.policy], fontsize=7)
    axs[0].set_xlabel("Energy saving vs always large (%)")
    axs[1].set_xlabel("Accuracy change vs always large (pp)")
    axs[0].set_title("Energy (test half, 400 items)", loc="left")
    axs[1].set_title("Accuracy", loc="left")
    axs[0].set_xlim(-190, 70), axs[1].set_xlim(-23, 11)
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig5_policies")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5):
        f()
    print("figures written to", OUT)
