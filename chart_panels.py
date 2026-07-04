#!/usr/bin/env python3
"""Separate small-multiple charts — one panel per fuel (actual + forecast)."""
import json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import predict as P

OUT = sys.argv[1] if len(sys.argv) > 1 else "bbm-panels.png"
BG = "#0B0F0E"; MUTE = "#7E938D"; TEXT = "#E8F1EE"; AMBER = "#E8B84B"
COLORS = {
    "Pertamax (RON 92)": "#2DD4BF",
    "Pertamax Green (RON 95)": "#6EE7B7",
    "Pertamax Turbo (RON 98)": "#E8B84B",
    "Dexlite (CN 51)": "#60A5FA",
}
P.load_env()
market = json.load(open(os.path.join(P.DATA, "market.json")))
hist = json.load(open(os.path.join(P.DATA, "history.json")))

fig, axes = plt.subplots(2, 2, figsize=(11, 7), dpi=200)
fig.patch.set_facecolor(BG)
fy, fm = P.next_eff_month()

for ax, (fuel, color) in zip(axes.flat, COLORS.items()):
    ax.set_facecolor(BG)
    rows = hist[fuel]; months = [r["month"] for r in rows]; prices = [r["price"] for r in rows]
    x = list(range(len(months)))
    ax.plot(x, prices, "-o", color=color, lw=2.2, ms=4, zorder=3)
    # forecast
    cal = P.calibrate(fuel, market)
    if cal:
        est = P.estimate(fuel, market, cal, fy, fm)
        if est:
            fxp = len(months)
            ax.errorbar(fxp, est[0], yerr=cal["mae"], fmt="*", color=AMBER, ms=13, ecolor=AMBER, elinewidth=1.5, capsize=4, zorder=4)
            ax.plot([x[-1], fxp], [prices[-1], est[0]], ":", color=AMBER, lw=1.3)
            x = x + [fxp]; months = months + [f"{fy}-{fm:02d}"]
    # biggest hike %
    jumps = [(i, prices[i]-prices[i-1]) for i in range(1, len(prices))]
    i, d = max(jumps, key=lambda t: t[1]); pct = 100*d/prices[i-1]
    if pct > 8:
        ax.annotate(f"+{pct:.0f}%", (i, prices[i]), textcoords="offset points", xytext=(2, 6), color=color, fontsize=9, fontweight="bold")
    ax.set_title(fuel, color=TEXT, fontsize=11, fontweight="bold", loc="left", pad=6)
    ax.set_xticks(x); ax.set_xticklabels([m[2:] for m in months], color=MUTE, fontsize=7.5, rotation=0)
    ax.tick_params(colors=MUTE, length=0)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
    for lbl in ax.get_yticklabels(): lbl.set_color(MUTE); lbl.set_fontsize(8)
    for s in ax.spines.values(): s.set_color("#1f2d2a")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#16211f", lw=0.7)

fig.suptitle("Each market-priced BBM — 2026, with next-month forecast (★)", color=TEXT, fontsize=14, fontweight="bold", x=0.012, ha="left", y=0.99)
fig.text(0.012, 0.01, "teal/amber/blue = actual · ★ = model forecast · palugadahub.com", color=MUTE, fontsize=8)
plt.tight_layout(rect=[0, 0.02, 1, 0.96])
plt.savefig(OUT, facecolor=BG, bbox_inches="tight")
print("saved", OUT)
