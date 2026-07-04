#!/usr/bin/env python3
"""Scorecard chart: June forecast (direction + range) vs actual July 2026 print, per fuel.
Shows the honest story: direction 4/4 correct, Turbo actual inside the predicted range."""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

OUT = sys.argv[1] if len(sys.argv) > 1 else "bbm-scorecard.png"
BG = "#0B0F0E"; TEAL = "#2DD4BF"; MUTE = "#7E938D"; TEXT = "#E8F1EE"; AMBER = "#E8B84B"; RED = "#EF6461"; GREEN = "#5FD08A"

# June state, June forecast (direction + range where the model gave one), actual July 1
# formula fuels get a numeric range; held fuels were forecast "flat"
rows = [
    # fuel, june_price, forecast_dir, lo, hi, actual, kind
    ("Pertamax\nTurbo (98)", 20750, "TURUN", 18900, 21050, 19300, "formula"),
    ("Dexlite (51)",         23000, "TURUN", None,  None,  19700, "formula"),
    ("Pertamax (92)",        16250, "FLAT",  None,  None,  16250, "held"),
    ("Pertamax\nGreen (95)", 17000, "FLAT",  None,  None,  17000, "held"),
]

fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)

xs = range(len(rows))
for i, (fuel, jun, d, lo, hi, act, kind) in enumerate(rows):
    # forecast range band (formula fuels)
    if lo and hi:
        ax.plot([i, i], [lo, hi], color=TEAL, lw=9, alpha=0.30, solid_capstyle="round", zorder=1)
    # June price (hollow) -> July actual (filled), arrow shows the move
    ax.scatter(i, jun, s=70, facecolors="none", edgecolors=MUTE, lw=1.8, zorder=3)
    moved_down = act < jun
    col = GREEN if (d == "TURUN" and moved_down) or (d == "FLAT" and act == jun) else RED
    ax.annotate("", xy=(i, act), xytext=(i, jun),
                arrowprops=dict(arrowstyle="->", color=col, lw=2.2, alpha=0.9), zorder=2)
    ax.scatter(i, act, s=130, color=col, zorder=4, edgecolors=BG, lw=1.5)
    ax.text(i + 0.13, act, f"Rp{act:,}".replace(",", "."), color=TEXT, fontsize=9, va="center", ha="left", zorder=5)
    if kind != "held":
        ax.text(i + 0.13, jun, f"Jun Rp{jun:,}".replace(",", "."), color=MUTE, fontsize=7.5, va="center", ha="left")
    else:
        ax.text(i, act - 550, "held (as forecast)", color=MUTE, fontsize=7.5, va="center", ha="center")
    # verdict tick
    ax.text(i, hi + 350 if hi else max(jun, act) + 500, "direction hit", color=col, fontsize=8, ha="center", fontweight="bold")

ax.set_xticks(list(xs)); ax.set_xticklabels([r[0] for r in rows], color=TEXT, fontsize=9)
ax.set_ylabel("Rp / litre (Jabodetabek)", color=MUTE, fontsize=9)
ax.tick_params(colors=MUTE)
for s in ax.spines.values(): s.set_color("#20302B")
ax.grid(axis="y", color="#18231F", lw=0.7)
ax.set_ylim(15000, 24500)

ax.set_title("June forecast vs reality, 1 July 2026", color=TEXT, fontsize=14, fontweight="bold", pad=26, loc="left")
ax.text(0, 1.045, "Direction correct on all four fuels. Turbo's actual landed inside the forecast range.", transform=ax.transAxes,
        color=MUTE, fontsize=9.5, ha="left")

legend = [
    Patch(facecolor=TEAL, alpha=0.30, label="Forecast range (formula fuels)"),
    plt.Line2D([0], [0], marker="o", color=BG, markerfacecolor="none", markeredgecolor=MUTE, label="June price", lw=0),
    plt.Line2D([0], [0], marker="o", color=BG, markerfacecolor=GREEN, label="July actual (direction hit)", lw=0),
]
ax.legend(handles=legend, loc="lower left", facecolor="#111A17", edgecolor="#20302B", labelcolor=TEXT, fontsize=8)
ax.text(0.995, -0.13, "palugadahub.com · data: Pertamina + Yahoo Finance", transform=ax.transAxes,
        color="#4A5B55", fontsize=7.5, ha="right")

plt.tight_layout()
plt.savefig(OUT, facecolor=BG, bbox_inches="tight")
print("wrote", OUT)
