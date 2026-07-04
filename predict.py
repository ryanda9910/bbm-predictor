#!/usr/bin/env python3
"""BBM Price Predictor — an AI agent that forecasts the direction, date and
estimated price of Indonesia's market-priced fuels (Pertamax / Turbo / Green /
Dex) from world oil + USD/IDR, with a Google-Trends + news sentiment overlay.

  fetch       pull oil (RBOB/Brent) + USD/IDR, cache to data/
  trends      Google Trends interest in "harga bbm naik" etc. (anticipation)
  news        Indonesian energy headlines + sentiment
  backtest    calibrate the model on history.json, report accuracy (MAE + direction)
  predict     per-fuel forecast: direction, est price, date, confidence, drivers
  log         the agent's reasoning log

Honest: market fuels reprice ~the 1st of each month via a MOPS+kurs formula.
We proxy MOPS with RBOB/Brent (free) → estimates are DIRECTIONAL, not exact rupiah.
"""
import json, os, sys, datetime, statistics

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)
LOG = os.path.join(DATA, "agent.log")
ENVF = os.path.expanduser("~/.hermes/.env")
LITERS_PER_BBL = 159.0

# market-priced fuels: proxy = oil future that best tracks the product.
# current prices = VERIFIED, Jakarta, per 10 Jun 2026 (see history.json sources).
FUELS = {
    "Pertamax (RON 92)":        {"proxy": "RB=F", "current": 16250},
    "Pertamax Green (RON 95)":  {"proxy": "RB=F", "current": 17000},
    "Pertamax Turbo (RON 98)":  {"proxy": "RB=F", "current": 20750},
    "Dexlite (CN 51)":          {"proxy": "BZ=F", "current": 23000},
}

def log(action, msg):
    line = f"{datetime.datetime.now().isoformat(timespec='seconds')}  [{action}] {msg}"
    open(LOG, "a").write(line + "\n"); print("· " + msg)
def jload(p, d): return json.load(open(p)) if os.path.exists(p) else d
def jsave(p, o): json.dump(o, open(p, "w"), ensure_ascii=False, indent=2, default=str)

def load_env():
    if os.path.exists(ENVF):
        for ln in open(ENVF):
            if "=" in ln and not ln.startswith("#"):
                k, v = ln.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

# ── data ──────────────────────────────────────────────────────────────────
def yf_series(symbol, period="2y"):
    import yfinance as yf
    df = yf.Ticker(symbol).history(period=period, interval="1d")
    return {d.strftime("%Y-%m-%d"): round(float(c), 4) for d, c in df["Close"].dropna().items()}

def fetch():
    log("fetch", "Goal: forecast next BBM adjustment. Pulling world oil + USD/IDR…")
    out = {}
    for sym in ["RB=F", "BZ=F", "IDR=X"]:
        try:
            s = yf_series(sym)
            out[sym] = s
            last = list(s.values())[-1]
            log("fetch", f"{sym}: {len(s)} days, latest {last}")
        except Exception as e:
            log("fetch", f"{sym} FAILED: {e}")
    jsave(os.path.join(DATA, "market.json"), out)
    log("fetch", "Saved market series → data/market.json")

# pricing window for an effective month M (the ~MOPS averaging window):
# ~25th of two months before → 24th of the month before.
def window(eff_year, eff_month):
    end = datetime.date(eff_year, eff_month, 1) - datetime.timedelta(days=7)      # ~24th prev month
    start = (datetime.date(eff_year, eff_month, 1) - datetime.timedelta(days=37)) # ~25th two months prior
    return start, end

def avg_in(series, start, end):
    vals = [v for d, v in series.items() if start <= datetime.date.fromisoformat(d) <= end]
    return statistics.fmean(vals) if vals else None

def oil_idr_per_liter(proxy_avg_usd_bbl, usdidr):   # the model's single driver term
    return (proxy_avg_usd_bbl / LITERS_PER_BBL) * usdidr

# ── model: price ≈ A·(oil_idr_per_liter) + B, fit per fuel on history ───────
def calibrate(fuel, market):
    hist = jload(os.path.join(DATA, "history.json"), {}).get(fuel, [])
    proxy = FUELS[fuel]["proxy"]
    xs, ys = [], []
    for row in hist:
        y, m = map(int, row["month"].split("-"))
        s, e = window(y, m)
        pa = avg_in(market.get(proxy, {}), s, e); fx = avg_in(market.get("IDR=X", {}), s, e)
        if pa and fx:
            xs.append(oil_idr_per_liter(pa, fx)); ys.append(row["price"])
    if len(xs) < 3: return None
    import numpy as np
    A, B = np.polyfit(xs, ys, 1)
    pred = [A * x + B for x in xs]
    mae = statistics.fmean(abs(p - a) for p, a in zip(pred, ys))
    return {"A": A, "B": B, "mae": mae, "n": len(xs), "xs": xs, "ys": ys}

def next_eff_month():
    t = datetime.date.today()
    return (t.year + (t.month == 12), 1 if t.month == 12 else t.month + 1)

def estimate(fuel, market, cal, y, m):
    proxy = FUELS[fuel]["proxy"]
    s, e = window(y, m)
    pa = avg_in(market.get(proxy, {}), s, e); fx = avg_in(market.get("IDR=X", {}), s, e)
    if not pa or not fx: return None
    return cal["A"] * oil_idr_per_liter(pa, fx) + cal["B"], pa, fx

def backtest():
    load_env(); market = jload(os.path.join(DATA, "market.json"), {})
    if not market: log("backtest", "No market data — run fetch first."); return
    log("backtest", "Calibrating model on history & scoring direction + MAE…")
    print(f"\n📈 Backtest (model: price ≈ A·oil_idr/L + B)")
    for fuel in FUELS:
        cal = calibrate(fuel, market)
        if not cal: print(f"  {fuel}: not enough history"); continue
        # direction accuracy: sign of month-over-month change, model vs actual
        ys, preds = cal["ys"], [cal["A"]*x + cal["B"] for x in cal["xs"]]
        hits = sum((preds[i]-preds[i-1] > 0) == (ys[i]-ys[i-1] > 0) for i in range(1, len(ys)))
        acc = 100 * hits / max(1, len(ys)-1)
        print(f"  {fuel:26} n={cal['n']:2}  MAE Rp{cal['mae']:,.0f}  direction {acc:.0f}%")

def trends():
    log("trends", "Reading Google Trends anticipation for 'harga bbm naik'…")
    try:
        from pytrends.request import TrendReq
        p = TrendReq(hl="id-ID", tz=420)
        p.build_payload(["harga bbm naik", "pertamax"], timeframe="today 3-m", geo="ID")
        df = p.interest_over_time()
        col = "harga bbm naik"
        recent = df[col].tail(4).mean(); base = df[col].mean()
        z = (recent - base) / (df[col].std() or 1)
        jsave(os.path.join(DATA, "trends.json"), {"recent": float(recent), "base": float(base), "z": float(z)})
        log("trends", f"'harga bbm naik' recent {recent:.0f} vs avg {base:.0f} (z={z:+.2f})")
    except Exception as e:
        log("trends", f"trends unavailable ({e}) — overlay skipped")

def news():
    load_env()
    log("news", "Scanning Indonesian energy headlines…")
    feeds = ["https://www.cnbcindonesia.com/news/rss", "https://finance.detik.com/rss"]
    try:
        import feedparser
        heads = []
        for f in feeds:
            for e in feedparser.parse(f).entries[:25]:
                t = e.get("title", "")
                if any(k in t.lower() for k in ["bbm", "pertamax", "pertalite", "minyak", "harga bbm", "solar", "subsidi"]):
                    heads.append(t)
        heads = heads[:8]
        jsave(os.path.join(DATA, "news.json"), {"headlines": heads})
        for h in heads: print("  • " + h)
        log("news", f"{len(heads)} relevant headlines captured")
    except Exception as e:
        log("news", f"news unavailable ({e})")

def predict():
    load_env(); market = jload(os.path.join(DATA, "market.json"), {})
    if not market: log("predict", "No market data — run fetch first."); return
    y, m = next_eff_month()
    tr = jload(os.path.join(DATA, "trends.json"), {})
    log("predict", f"Forecasting the {y}-{m:02d}-01 adjustment from oil + kurs (+ sentiment)…")
    print(f"\n⛽ BBM forecast — effective {datetime.date(y,m,1):%d %b %Y}\n")
    for fuel, meta in FUELS.items():
        cal = calibrate(fuel, market)
        if not cal: print(f"{fuel}: insufficient history\n"); continue
        est_tuple = estimate(fuel, market, cal, y, m)
        if not est_tuple: print(f"{fuel}: no window data\n"); continue
        est, pa, fx = est_tuple
        cur = meta["current"]
        diff = est - cur
        arrow = "↑ NAIK" if diff > 150 else ("↓ TURUN" if diff < -150 else "→ TETAP")
        lo, hi = round((est-cal["mae"])/50)*50, round((est+cal["mae"])/50)*50
        # confidence: closeness vs model error, nudged by trend anticipation
        base_conf = max(35, min(90, 100 - 100*cal["mae"]/cur))
        conf = min(95, base_conf + (8 if (tr.get("z", 0) > 1 and diff > 0) else 0))
        print(f"{fuel}")
        print(f"  Verdict:   {arrow}   est ~Rp{round(est/50)*50:,}  (range Rp{lo:,}–{hi:,})")
        print(f"  Now:       Rp{cur:,}   →  Δ Rp{diff:+,.0f}")
        print(f"  When:      {datetime.date(y,m,1):%d %b %Y} (monthly adjustment)")
        print(f"  Drivers:   oil-proxy Rp{oil_idr_per_liter(pa,fx):,.0f}/L · kurs {fx:,.0f}")
        print(f"  Confidence:{conf:.0f}%  (model MAE Rp{cal['mae']:,.0f})")
        if tr: print(f"  Sentiment: 'harga bbm naik' z={tr.get('z',0):+.2f}")
        print()
    print("⚠ Directional estimate from free data (RBOB/Brent proxy ≠ paid MOPS). Not financial advice.")

def subsidy():
    load_env(); market = jload(os.path.join(DATA, "market.json"), {})
    fis = jload(os.path.join(DATA, "fiscal.json"), {})
    if not market or not fis: log("subsidy", "Need market.json + fiscal.json (run fetch)."); return
    y, m = next_eff_month()
    log("subsidy", "Gauging how long Pertalite/Biosolar subsidy can hold (gap + fiscal load)…")
    print(f"\n🏛️  State fiscal condition (as of {fis.get('as_of')})")
    print(f"  Energy subsidy+compensation: Rp{fis['energy_subsidy_compensation_realization_T']}T  ({fis['pct_of_apbn_allocation']}% of APBN allocation, by Q1)")
    print(f"  Budget deficit: {fis['budget_deficit_pct']}% · crude ~${fis['crude_usd_bbl']}/bbl · each +$1 = +Rp{fis['oil_sensitivity_rp_per_usd_T']}T")
    print(f"  Policy: {fis['commitment']}")
    for me_ in fis.get("measures", []): print(f"    – {me_}")
    print(f"\n⛽ Subsidy strain — effective {datetime.date(y,m,1):%b %Y}")
    # annualised fiscal pressure: Q1 already used 26.6% of the allocation
    fiscal_strain = min(100, fis["pct_of_apbn_allocation"] * 4 / 1.0)   # ~106 → capped
    for fuel, meta in fis["subsidized"].items():
        ref = meta["ref"]; sub = meta["price"]; refcur = FUELS[ref]["current"]
        gap = refcur - sub
        cal = calibrate(ref, market); est = estimate(ref, market, cal, y, m) if cal else None
        gap_f = (est[0] - sub) if est else gap
        gap_pct = 100 * gap / refcur
        strain = min(100, 0.55 * gap_pct + 0.45 * fiscal_strain + (10 if gap_f > gap else 0))
        band = "EXTREME" if strain >= 75 else ("HIGH" if strain >= 55 else ("MODERATE" if strain >= 40 else "LOW"))
        trend = "widening ↑" if gap_f > gap + 50 else ("narrowing ↓" if gap_f < gap - 50 else "flat →")
        print(f"\n{fuel}  (subsidised Rp{sub:,})")
        print(f"  vs market ({ref} Rp{refcur:,}):  subsidy gap Rp{gap:,}/L  ({gap_pct:.0f}% of real price)")
        print(f"  Next month: ref est ~Rp{round(est[0]/50)*50:,} → gap {trend} to ~Rp{round(gap_f/50)*50:,}/L" if est else "  Next month: n/a")
        print(f"  STRAIN: {band} ({strain:.0f}/100)")
    print("\n🔮 Verdict — how long can it hold?")
    print("  • THROUGH 2026: held. Govt committed + managing via quotas/CC limits, not price.")
    print("  • Strain is structural-high: gap is wide and oil >$100 keeps the bill rising (+Rp6.7T per $1).")
    print("  • Hike risk concentrates in 2027 / a sharper oil break — when the APBN gap, not the pump, forces the call.")
    print("\n⚠ Subsidy timing is a political-fiscal decision, not a formula. This gauges PRESSURE, not a date.")

def show_log(): print(open(LOG).read() if os.path.exists(LOG) else "(no log)")

CMDS = {"fetch": fetch, "trends": trends, "news": news, "backtest": backtest, "predict": predict, "subsidy": subsidy, "log": show_log}
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "predict"
    (CMDS.get(cmd) or (lambda: print("usage: predict.py", "|".join(CMDS))))()
