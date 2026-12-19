"""Study overview figure (Figure 1 of the round-3 manuscript): the measurement and decision pipeline.

Usage: python figures/make_overview.py   (from experiments/paper1_round3)
Writes fig0_overview.png (300 dpi) and fig0_overview.pdf to figures/.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, EDGE, FILL = "#191919", "#666666", "#b5c7dd", "#eef4fb"

plt.rcParams.update({"font.family": "sans-serif", "text.color": INK, "savefig.dpi": 300,
                     "mathtext.fontset": "dejavusans"})

W, H = 12.0, 3.55
fig = plt.figure(figsize=(7.2, 7.2 * H / W))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")

bw, bh, by, gap = 1.70, 1.5, 0.95, 0.3
xs = [0.08 + i * (bw + gap) for i in range(6)]


def stage(i, title, sub, fill=FILL, edge=EDGE, tcolor=INK, scolor=INK2):
    x = xs[i]
    ax.add_patch(FancyBboxPatch((x, by), bw, bh, boxstyle="round,pad=0,rounding_size=0.12",
                                facecolor=fill, edgecolor=edge, linewidth=1.0))
    ax.add_patch(Circle((x + 0.2, by + bh - 0.2), 0.13, facecolor=BLUE if fill == FILL else "white",
                        edgecolor="none"))
    ax.text(x + 0.2, by + bh - 0.205, str(i + 1), ha="center", va="center", fontsize=7,
            fontweight="bold", color="white" if fill == FILL else INK)
    ax.text(x + bw / 2, by + bh * 0.56, title, ha="center", va="center", fontsize=8.6, fontweight="bold",
            color=tcolor)
    if sub:
        ax.text(x + bw / 2, by + bh * 0.25, sub, ha="center", va="center", fontsize=7, color=scolor,
                linespacing=1.3)


def arrow(p0, p1, **kw):
    style = dict(arrowstyle="-|>", mutation_scale=11, color=INK2, linewidth=1.1, shrinkA=0, shrinkB=0)
    style.update(kw)
    ax.add_patch(FancyArrowPatch(p0, p1, **style))


stage(0, "Prompt", "context or\nexamples + task")
# Stage 2: the two kinds of intervention as pills.
x = xs[1]
ax.add_patch(FancyBboxPatch((x, by), bw, bh, boxstyle="round,pad=0,rounding_size=0.12",
                            facecolor=FILL, edgecolor=EDGE, linewidth=1.0))
ax.add_patch(Circle((x + 0.2, by + bh - 0.2), 0.13, facecolor=BLUE, edgecolor="none"))
ax.text(x + 0.2, by + bh - 0.205, "2", ha="center", va="center", fontsize=7, fontweight="bold", color="white")
ax.text(x + bw / 2, by + bh * 0.56 + 0.1, "Intervention", ha="center", va="center", fontsize=8.6, fontweight="bold")
for j, (lab, col) in enumerate([("Compress input", ORANGE), ("Control output", AQUA)]):
    py = by + 0.5 - j * 0.38
    ax.add_patch(FancyBboxPatch((x + 0.14, py), bw - 0.28, 0.29, boxstyle="round,pad=0,rounding_size=0.16",
                                facecolor=col, edgecolor="none"))
    ax.text(x + bw / 2, py + 0.145, lab, ha="center", va="center", fontsize=6.6, fontweight="bold", color="white")
stage(2, "Local LLM", "served on\none GPU")
stage(3, "Energy meter", "GPU counter,\nidle removed")
stage(4, "Break-even\nmodel", r"$L^{*}$, $N^{*}$, rebound $R$")
stage(5, "Decision", "apply only if it\nsaves energy and\nkeeps accuracy", fill=BLUE, edge=BLUE,
      tcolor="white", scolor="white")

for i in range(5):
    arrow((xs[i] + bw, by + bh / 2), (xs[i + 1], by + bh / 2))

# Feedback loop: the decision selects the intervention.
arrow((xs[5] + bw / 2, by + bh), (xs[1] + bw / 2, by + bh), connectionstyle="arc3,rad=0.18",
      linestyle=(0, (3, 2)), color=BLUE)
ax.text((xs[1] + xs[5]) / 2 + bw / 2, 3.3, "choose the intervention per prompt", ha="center", va="center",
        fontsize=7.2, color=BLUE, style="italic")

# Where each experiment sits (one short tag per stage).
for i, tag in enumerate(["E2", "E3 · E4", "E4", "Step 0", "E1", "E6"]):
    cx = xs[i] + bw / 2
    ax.plot([cx, cx], [by - 0.06, by - 0.2], color=EDGE, linewidth=0.9)
    ax.add_patch(FancyBboxPatch((cx - 0.42, 0.42), 0.84, 0.3, boxstyle="round,pad=0,rounding_size=0.15",
                                facecolor="white", edgecolor=EDGE, linewidth=0.9))
    ax.text(cx, 0.57, tag, ha="center", va="center", fontsize=7, color=INK2, fontweight="bold")
ax.text(W / 2, 0.15, "Experiment that tests each stage", ha="center", va="center", fontsize=6.8, color=INK2)

for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig0_overview.{ext}", facecolor="white")
plt.close(fig)
print("wrote", OUT / "fig0_overview.png")
