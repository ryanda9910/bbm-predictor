#!/usr/bin/env python3
"""Subsidy-strain gauge chart for Pertalite & Biosolar."""
import json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import predict as P

OUT = sys.argv[1] if len(sys.argv) > 1 else "bbm-subsidy.png"
BG = "#0B0F0E"; MUTE = "#7E938D"; TEXT = "#E8F1EE"
BAND = {"LOW": "#34D399", "MODERATE": "#2DD4BF", "HIGH": "#E8B84B", "EXTREME": "#EF6F6F"}

P.load_env()
market = json.load(open(os.path.join(P.DATA, "market.json")))
fis = json.load(open(os.path.join(P.DATA, "fiscal.json")))
fiscal_strain = min(100, fis["pct_of_apbn_allocation"] * 4)
rows = []
for fuel, meta in fis["subsidized"].items():
    ref = meta["ref"]; sub = meta["price"]; refcur = P.FUELS[ref]["current"]
    gap = refcur - sub; gap_pct = 100 * gap / refcur
    strain = min(100, 0.55 * gap_pct + 0.45 * fiscal_strain)
    band = "EXTREME" if strain >= 75 else ("HIGH" if strain >= 55 else ("MODERATE" if strain >= 40 else "LOW"))
    rows.append((fuel, sub, ref, refcur, gap, gap_pct, strain, band))

fig, ax = plt.subplots(figsize=(10, 4.6), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
names = [r[0] for r in rows]
ax.barh(names, [100]*len(rows), color="#16211f", height=0.5, zorder=1)
for i, r in enumerate(rows):
    ax.barh(i, r[6], color=BAND[r[7]], height=0.5, zorder=2)
    ax.text(r[6]-1.5, i, f"{r[6]:.0f}", va="center", ha="right", color=BG, fontsize=12, fontweight="bold", zorder=3)
    ax.text(101, i, f"{r[7]}", va="center", ha="left", color=BAND[r[7]], fontsize=11, fontweight="bold")
    ax.text(1.5, i+0.32, f"subsidised Rp{r[1]:,} · gap Rp{r[4]:,}/L ({r[5]:.0f}% of real price, vs {r[2].split('(')[0].strip()})",
            va="center", ha="left", color=MUTE, fontsize=8.5)
ax.set_xlim(0, 128); ax.set_ylim(-0.6, len(rows)-0.2)
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks([]); ax.tick_params(colors=MUTE, length=0)
for lbl in ax.get_yticklabels(): lbl.set_color(TEXT); lbl.set_fontsize(12); lbl.set_fontweight("bold")
ax.set_title("Subsidy strain — how hard is each subsidy to hold?", color=TEXT, fontsize=14, fontweight="bold", loc="left", pad=14)
fig.text(0.012, 0.02, f"Energy subsidy Rp{fis['energy_subsidy_compensation_realization_T']}T ({fis['pct_of_apbn_allocation']}% of APBN by Q1) · deficit {fis['budget_deficit_pct']}% · crude ~${fis['crude_usd_bbl']} (+$1 = +Rp{fis['oil_sensitivity_rp_per_usd_T']}T) · held to end-2026 · palugadahub.com",
         color=MUTE, fontsize=7.5)
plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(OUT, facecolor=BG, bbox_inches="tight")
print("saved", OUT)
