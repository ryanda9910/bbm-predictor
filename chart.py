#!/usr/bin/env python3
"""Branded chart: actual Pertamax price vs the model's fit + next-month forecast."""
import json, os, sys, datetime, statistics
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import predict as P

OUT = sys.argv[1] if len(sys.argv) > 1 else "bbm-chart.png"
BG = "#0B0F0E"; TEAL = "#2DD4BF"; MUTE = "#7E938D"; TEXT = "#E8F1EE"; AMBER = "#E8B84B"
FUEL = sys.argv[2] if len(sys.argv) > 2 else "Pertamax Turbo (RON 98)"

P.load_env()
market = json.load(open(os.path.join(P.DATA, "market.json")))
hist = json.load(open(os.path.join(P.DATA, "history.json")))[FUEL]
cal = P.calibrate(FUEL, market)

months = [h["month"] for h in hist]
actual = [h["price"] for h in hist]
model = []
for h in hist:
    y, m = map(int, h["month"].split("-"))
    est = P.estimate(FUEL, market, cal, y, m)
    model.append(est[0] if est else None)

fy, fm = P.next_eff_month()
fest = P.estimate(FUEL, market, cal, fy, fm)[0]
fmonth = f"{fy}-{fm:02d}"
x = list(range(len(months))); fx = len(months)

fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.plot(x, actual, "-o", color=TEAL, lw=2.4, ms=6, label="Actual price", zorder=3)
ax.plot(x, model, "--", color=MUTE, lw=1.8, label="Model estimate", zorder=2)
# forecast point + error band
mae = cal["mae"]
ax.errorbar(fx, fest, yerr=mae, fmt="*", color=AMBER, ms=18, ecolor=AMBER, elinewidth=2, capsize=5, zorder=4, label="Forecast")
ax.plot([x[-1], fx], [actual[-1], fest], ":", color=AMBER, lw=1.6, zorder=2)
ax.annotate(f"~Rp{round(fest/50)*50:,.0f}", (fx, fest), textcoords="offset points", xytext=(10, 10), color=AMBER, fontsize=11, fontweight="bold")

labels = months + [fmonth + "\n(forecast)"]
ax.set_xticks(x + [fx]); ax.set_xticklabels([m[2:] for m in months] + [fmonth[2:] + "\n(fcst)"], fontsize=8.5, color=MUTE)
ax.tick_params(colors=MUTE, length=0)
for lbl in ax.get_yticklabels(): lbl.set_color(MUTE); lbl.set_fontsize(9)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"Rp{v/1000:.0f}k"))
for s in ax.spines.values(): s.set_color("#1f2d2a")
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
ax.grid(axis="y", color="#16211f", lw=0.8)

ys, preds = cal["ys"], [cal["A"]*xx + cal["B"] for xx in cal["xs"]]
hits = sum((preds[i]-preds[i-1] > 0) == (ys[i]-ys[i-1] > 0) for i in range(1, len(ys)))
acc = 100 * hits / max(1, len(ys)-1)
ax.set_title(f"{FUEL} — model vs actual, + next-month forecast",
             color=TEXT, fontsize=14, fontweight="bold", loc="left", pad=14)
fig.text(0.012, 0.015, f"backtest: {acc:.0f}% direction · MAE Rp{mae:,.0f} · oil+kurs model · palugadahub.com", color=MUTE, fontsize=8)
leg = ax.legend(loc="upper left", frameon=False, fontsize=9)
for t in leg.get_texts(): t.set_color(TEXT)
plt.tight_layout()
plt.savefig(OUT, facecolor=BG, bbox_inches="tight")
print("saved", OUT)
