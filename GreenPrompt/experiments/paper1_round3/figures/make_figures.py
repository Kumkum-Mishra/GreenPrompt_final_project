"""Figures for E4/E5/E6 (Paper 1, round 3). Reads only the frozen analysis outputs.

Fig. 1  Net saving by intervention, model and compressible length (H4, H5 regime map)
Fig. 2  Where the saving goes: LLMLingua-2 decomposed with E1 coefficients (E5 rebound)
Fig. 3  Predicted vs measured saving on the held-out half (H6)
Fig. 4  Energy saving vs accuracy change per cell, with the -5 pp guard (trade-off)

Usage: python figures/make_figures.py   (from experiments/paper1_round3)
Writes PNG (300 dpi) and PDF to figures/.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
E4, E1, OUT = ROOT / "runs_gpu" / "e4", ROOT / "runs_gpu" / "e1", ROOT / "figures"

# Validated categorical slots 1-3 (all-pairs, light surface); every series also has its own marker.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = {"I2": ("FT-Rewriter (FLAN-T5)", BLUE, "o"),
          "I3": ("LLMLingua-2", ORANGE, "s"),
          "I4": ("Output control", AQUA, "^")}
MODELS = {"llama3.2:latest": "Llama 3.2 3B", "mistral:7b-instruct-v0.3-q4_0": "Mistral 7B"}
WL = {"A": "SQuAD (context ladder)", "B": "GSM8K (demonstration ladder)"}

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False, "savefig.dpi": 300,
})

cells = pd.read_csv(E4 / "e4_cells.csv")
rows = pd.read_csv(E4 / "e4_rows.csv")
brk = pd.read_csv(E4 / "e4_breakeven.csv")
# L* with kappa = c_p + c_x*T_out (Equation 5, as preregistered); see gpu/supp_final_checks.py
brk = brk.merge(pd.read_csv(E4.parent / "supp" / "table12_lstar_kappa.csv")[["model", "workload", "condition", "L_star_kappa"]],
                on=["model", "workload", "condition"], how="left")
coef = pd.read_csv(E1 / "e1_coefficients.csv").set_index("model")

# Mean compressible-segment length per level (context tokens for A, demonstration tokens for B).
seg = rows[rows.condition == "I0"].groupby(["workload", "level"]).seg_tok.mean()


def style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.axhline(0, color=INK2, linewidth=0.8)


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------- Fig. 1: regime map ----------------
fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.4), sharey="row")
for r, w in enumerate(["A", "B"]):
    for c, m in enumerate(MODELS):
        ax = axes[r, c]
        style(ax)
        for k, (lab, col, mk) in SERIES.items():
            d = cells[(cells.model == m) & (cells.workload == w) & (cells.condition == k)].sort_values("level")
            if k == "I3":
                d = d[d.changed_share > 0]  # k = 0 has no demonstrations to compress
            x = np.array([seg[(w, lv)] for lv in d.level])
            ax.errorbar(x, d.S_mean, yerr=[d.S_mean - d.S_lo, d.S_hi - d.S_mean], color=col, marker=mk,
                        markersize=5.5, linewidth=1.6, capsize=2.5, elinewidth=0.9, label=lab,
                        markeredgecolor="white", markeredgewidth=0.8)
        b = brk[(brk.model == m) & (brk.workload == w) & (brk.condition == "I3")].iloc[0]
        lstar = b.L_star_kappa
        xmax = 2350
        if lstar < xmax:
            ax.axvline(lstar, color=ORANGE, linestyle=(0, (4, 3)), linewidth=1.0)
            txt = f"predicted L* ≈ {lstar:,.0f} (LLMLingua-2)" if w == "A" else f"predicted L* ≈ {lstar:,.0f}\n(LLMLingua-2)"
            ax.annotate(txt, (lstar, 0.02 if w == "A" else 0.66), xycoords=("data", "axes fraction"),
                        xytext=(4, 0), textcoords="offset points", ha="left",
                        va="bottom" if w == "A" else "top", fontsize=7.5, color=INK2)
        else:
            ax.annotate(f"predicted L* ≈ {lstar:,.0f} (beyond range) →", (0.98, 0.97), xycoords="axes fraction",
                        ha="right", va="top", fontsize=7.5, color=INK2)
        ax.set_xlim(-60, xmax)
        if r == 0:
            ax.set_title(MODELS[m], fontweight="bold")
        if c == 0:
            ax.set_ylabel(f"{WL[w]}\nnet saving per request (J)")
        ax.set_xlabel("context tokens" if w == "A" else "demonstration tokens (k = 0, 2, 8, 16)")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.02))
fig.text(0.5, -0.01, "Net saving = E(original) − E(intervention) − compressor energy; bars are 95% bootstrap CIs. "
         "Above 0 = energy saved.", ha="center", fontsize=7.5, color=INK2)
fig.tight_layout(rect=(0, 0, 1, 0.96))
save(fig, "fig1_regime_map")

# ---------------- Fig. 2: decomposition of LLMLingua-2 saving (E1 coefficients, ex ante) ----------------
comp = []
for m in MODELS:
    k = coef.loc[m]
    d = rows[(rows.model == m) & (rows.condition == "I3") & ~rows.reused_I0]
    dTin, dTout = d.T_in - d.T_in_0, d.T_out - d.T_out_0
    inp = -(k.c_p * dTin + k.c_x * dTin * d.T_out_0)  # prompt-side saving (prefill + context-dependent decode)
    outp = -(k.c_d * dTout + k.c_x * d.T_in * dTout)  # output-side change (rebound when negative)
    g = pd.DataFrame({"workload": d.workload, "level": d.level, "inp": inp, "outp": outp, "C": -d.C})
    g = g.groupby(["workload", "level"]).mean().reset_index()
    g["model"] = m
    comp.append(g)
comp = pd.concat(comp)
comp.round(3).to_csv(OUT / "fig2_decomposition.csv", index=False)

fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.4), sharey="row")
parts = [("inp", "Prompt-side saving", BLUE), ("C", "Compressor energy", ORANGE), ("outp", "Output-length change (rebound)", AQUA)]
for r, w in enumerate(["A", "B"]):
    for c, m in enumerate(MODELS):
        ax = axes[r, c]
        style(ax)
        g = comp[(comp.model == m) & (comp.workload == w)].sort_values("level")
        x = np.arange(len(g))
        pos, neg = np.zeros(len(g)), np.zeros(len(g))
        for key, lab, col in parts:
            v = g[key].values
            bottom = np.where(v >= 0, pos, neg)
            ax.bar(x, v, bottom=bottom, width=0.55, color=col, edgecolor="white", linewidth=1.0, label=lab)
            pos, neg = pos + np.clip(v, 0, None), neg + np.clip(v, None, 0)
        meas = cells[(cells.model == m) & (cells.workload == w) & (cells.condition == "I3")].set_index("level")
        mm = meas.loc[g.level]
        ax.errorbar(x, mm.S_mean, yerr=[mm.S_mean - mm.S_lo, mm.S_hi - mm.S_mean], fmt="D", color=INK,
                    markersize=4.5, capsize=2.5, elinewidth=0.9, label="Measured net saving (95% CI)",
                    markeredgecolor="white", markeredgewidth=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels([f"{lv:,}" for lv in g.level] if w == "A" else [f"k={lv}" for lv in g.level])
        if r == 0:
            ax.set_title(MODELS[m], fontweight="bold")
        if c == 0:
            ax.set_ylabel(f"{WL[w]}\nJ per request")
        ax.set_xlabel("context level (tokens)" if w == "A" else "demonstrations")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.02))
fig.text(0.5, -0.01, "Bars: components predicted from E1 coefficients and the measured token changes "
         "(no E4 fitting). Diamonds: measured E4 saving.", ha="center", fontsize=7.5, color=INK2)
fig.tight_layout(rect=(0, 0, 1, 0.96))
save(fig, "fig2_rebound_decomposition")

# ---------------- Fig. 3: H6 predicted vs measured, held-out half ----------------
h6 = pd.read_csv(E4 / "e4_h6.csv").set_index("model")
bases = sorted(rows.base.unique())
cal = set(pd.Series(bases).sample(frac=0.5, random_state=42))
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.4))
for ax, m in zip(axes, MODELS):
    beta = np.array(eval(h6.loc[m, "coef"]))  # list written by e4_analyze.py
    inter = len(beta) == 4
    X = lambda ti, to: np.column_stack([np.ones(len(ti)), ti, to] + ([ti * to] if inter else []))  # noqa: E731
    te = rows[(rows.model == m) & ~rows.base.isin(cal) & (rows.condition != "I0") & ~rows.reused_I0]
    pred = X(te.T_in_0.values, te.T_out_0.values) @ beta - X(te.T_in.values, te.T_out.values) @ beta - te.C.values
    r2 = 1 - ((te.S - pred) ** 2).sum() / ((te.S - te.S.mean()) ** 2).sum()
    sign = (np.sign(te.S) == np.sign(pred)).mean()
    assert abs(r2 - h6.loc[m, "r2_S"]) < 1e-3, (r2, h6.loc[m, "r2_S"])  # same numbers as the frozen analysis
    lim = [min(pred.min(), te.S.min()) - 5, max(pred.max(), te.S.max()) + 5]
    ax.plot(lim, lim, color=INK2, linewidth=0.8, linestyle=(0, (4, 3)))
    ax.scatter(pred, te.S, s=9, color=BLUE, alpha=0.45, linewidths=0)
    ax.axhline(0, color=GRID, linewidth=0.6, zorder=0)
    ax.axvline(0, color=GRID, linewidth=0.6, zorder=0)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_aspect("equal")
    ax.set_title(MODELS[m], fontweight="bold")
    ax.set_xlabel("predicted net saving (J)")
    ax.set_ylabel("measured net saving (J)")
    ax.text(0.04, 0.96, f"n = {len(te)}\nR² = {r2:.3f}\ncorrect sign {sign:.1%}", transform=ax.transAxes,
            va="top", fontsize=8, color=INK)
fig.text(0.5, -0.02, "Held-out half of base items (seed 42). Model refit on E1 + calibration half; "
         "dashed line = perfect prediction.", ha="center", fontsize=7.5, color=INK2)
fig.tight_layout()
save(fig, "fig3_h6_prediction")

# ---------------- Fig. 4: energy vs accuracy trade-off ----------------
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.4), sharey=True)
for ax, m in zip(axes, MODELS):
    ax.axvspan(-80, -5, color="#f4f4f4", zorder=0)
    ax.axvline(-5, color=INK2, linewidth=0.8, linestyle=(0, (4, 3)))
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.axvline(0, color=GRID, linewidth=0.6)
    for k, (lab, col, mk) in SERIES.items():
        d = cells[(cells.model == m) & (cells.condition == k) & (cells.changed_share > 0)]
        ax.scatter(d.d_acc * 100, d.S_pct_of_E0, color=col, marker=mk, s=34, label=lab,
                   edgecolors="white", linewidths=0.8, zorder=3)
    ax.set_xlim(-30, 12)
    ax.set_title(MODELS[m], fontweight="bold")
    ax.set_xlabel("accuracy change (percentage points)")
    ax.text(-29, 44, "accuracy loss\n> 5 points", fontsize=7.5, color=INK2, va="top")
axes[0].set_ylabel("net energy saving (% of original)")
axes[0].set_ylim(-35, 48)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.04))
fig.text(0.5, -0.02, "One point per workload × length level (point estimates). Above 0 and right of the dashed line = saves energy "
         "within a 5-point accuracy margin.\nFiller removal (all within ±3%) and the old prototype (off-scale: up to −151%, −74 points) are omitted.", ha="center", fontsize=7.5, color=INK2)
fig.tight_layout(rect=(0, 0, 1, 0.95))
save(fig, "fig4_tradeoff")
print("figures written to", OUT)
