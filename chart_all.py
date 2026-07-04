#!/usr/bin/env python3
"""Multi-fuel chart: every market-priced BBM, 2026, with the big hikes annotated."""
import json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import predict as P

OUT = sys.argv[1] if len(sys.argv) > 1 else "bbm-all.png"
BG = "#0B0F0E"; MUTE = "#7E938D"; TEXT = "#E8F1EE"
COLORS = {
    "Pertamax (RON 92)": "#2DD4BF",
    "Pertamax Green (RON 95)": "#6EE7B7",
    "Pertamax Turbo (RON 98)": "#E8B84B",
    "Dexlite (CN 51)": "#60A5FA",
}
hist = json.load(open(os.path.join(P.DATA, "history.json")))

fig, ax = plt.subplots(figsize=(10.5, 6), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
months = None
for fuel, color in COLORS.items():
    rows = hist[fuel]
    months = [r["month"] for r in rows]
    prices = [r["price"] for r in rows]
    x = list(range(len(months)))
    ax.plot(x, prices, "-o", color=color, lw=2.4, ms=5, label=fuel, zorder=3)
    # annotate the biggest month-over-month jump
    jumps = [(i, prices[i] - prices[i-1]) for i in range(1, len(prices))]
    i, d = max(jumps, key=lambda t: t[1])
    pct = 100 * d / prices[i-1]
    if pct > 8:
        ax.annotate(f"+{pct:.0f}%", (x[i], prices[i]), textcoords="offset points",
                    xytext=(4, 8), color=color, fontsize=10, fontweight="bold")

ax.set_xticks(x); ax.set_xticklabels([m[2:] for m in months], color=MUTE, fontsize=10)
ax.tick_params(colors=MUTE, length=0)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"Rp{v/1000:.0f}k"))
for lbl in ax.get_yticklabels(): lbl.set_color(MUTE); lbl.set_fontsize(9)
for s in ax.spines.values(): s.set_color("#1f2d2a")
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
ax.grid(axis="y", color="#16211f", lw=0.8)
ax.set_title("Every market-priced BBM — Jakarta, 2026 (verified)", color=TEXT, fontsize=15, fontweight="bold", loc="left", pad=14)
fig.text(0.012, 0.015, "Oil spiked from ~28 Feb (Israel–Iran war). Pertamax/Green held Mar–May, jumped 10 Jun · palugadahub.com",
         color=MUTE, fontsize=8)
leg = ax.legend(loc="upper left", frameon=False, fontsize=9.5)
for t in leg.get_texts(): t.set_color(TEXT)
plt.tight_layout()
plt.savefig(OUT, facecolor=BG, bbox_inches="tight")
print("saved", OUT)
