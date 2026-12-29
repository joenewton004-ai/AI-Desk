"""Selling SPY options every month: does it beat simply holding SPY?

Rules fixed before running (owner chose "selling options", 2026-12-29):
  Each month, on the first trading day after the third Friday, sell options that expire on the
  next month's third Friday (~4 weeks) and hold them to expiry. Spare cash earns T-bills.
    P100      sell an at-the-money put, cash-secured (the full strike in T-bills)
    P95       sell a put 5% below the price, cash-secured
    CC100     own SPY, sell an at-the-money call (covered call)
    CC102     own SPY, sell a call 2% above the price
    SPREAD    sell the 95% put, buy the 90% put; 2 spreads per strike of cash (max loss 10%/month)
  Benchmark: SPY bought and held (with dividends), same monthly dates.
  PASS = a higher Sharpe (above T-bills) than SPY in BOTH halves (1996-2010 and 2011-2026) at the
  HIGH cost level. Costs per option leg = a share of its premium, paid on entry and again on exit
  if it ends in the money: low 2%, high 6% (plus $0.01 a share).

Option prices:
  1996-2026: Black-Scholes using the VIX as the volatility, scaled by moneyness with ratios
    measured on REAL SPY option prices (Alpaca daily bars, Feb 2024 - Dec 2026). Before 2024 the
    ratios are assumed to hold - rough, say so.
  2024-2026: the same trades on the real last-trade closes from Alpaca (trades, not quotes).
Caveats: American-style SPY options (early assignment ignored), month-end marks only (the worst
drop is measured on monthly closes for every row, so it understates intra-month falls).

Run: python research/options_selling.py -> research/output/options_selling.md (+ OPTIONS_SELLING.md by hand)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai_desk.options import black_scholes as bs  # noqa: E402

END = "2026-12-29"           # yfinance end is exclusive: the last bar is 2026-12-28 (a full day)
START = "1996-01-01"
DIV = 0.015                  # SPY dividend yield used in pricing
CACHE = ROOT / "data" / "backtest" / "spy_options_alpaca.json"
OUT = ROOT / "research" / "output" / "options_selling.md"
COSTS = {"low": 0.02, "high": 0.06}
MIN_COST = 0.01
STRATS = ["P100", "P95", "CC100", "CC102", "SPREAD"]
LEGS = {  # (kind, moneyness K/S, qty per unit: -1 = sold)
    "P100": [("put", 1.00, -1)],
    "P95": [("put", 0.95, -1)],
    "CC100": [("call", 1.00, -1)],
    "CC102": [("call", 1.02, -1)],
    "SPREAD": [("put", 0.95, -2), ("put", 0.90, 2)],
}
STOCK = {"CC100", "CC102"}
CALIB = [("put", 1.00), ("put", 0.95), ("put", 0.90), ("call", 1.00), ("call", 1.02)]


# ---------- data ----------
def load_prices() -> pd.DataFrame:
    import yfinance as yf
    from ai_desk.fundamentals.yahoo import with_retry
    out = {}
    for sym, name in (("SPY", "spy"), ("^VIX", "vix"), ("^IRX", "irx")):
        h = with_retry(lambda s=sym: yf.Ticker(s).history(start=START, end=END, auto_adjust=False))
        h.index = h.index.tz_localize(None).normalize()
        out[name] = h["Close"]
        if sym == "SPY":
            out["spy_adj"] = h["Adj Close"]
    df = pd.DataFrame(out).dropna(subset=["spy"]).ffill()
    return df


def third_fridays(idx: pd.DatetimeIndex) -> list[pd.Timestamp]:
    """Monthly expiry = the third Friday, or the trading day before it if that's a holiday."""
    res = []
    for p in pd.period_range(idx[0], idx[-1], freq="M"):
        d = pd.Timestamp(p.start_time)
        fridays = pd.date_range(d, d + pd.offsets.MonthEnd(0), freq="W-FRI")
        tf = fridays[2]
        avail = idx[idx <= tf]
        if len(avail) and avail[-1] >= tf - pd.Timedelta(days=3):
            res.append(avail[-1])
    return res


def cycles(idx: pd.DatetimeIndex) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(entry, expiry): enter the trading day after one expiry, expire at the next."""
    ex = third_fridays(idx)
    out = []
    for a, b in zip(ex[:-1], ex[1:]):
        after = idx[idx > a]
        if len(after) and after[0] < b:
            out.append((after[0], b))
    return out


def occ(expiry: pd.Timestamp, kind: str, strike: float) -> str:
    return f"SPY{expiry:%y%m%d}{'C' if kind == 'call' else 'P'}{int(round(strike * 1000)):08d}"


def fetch_real(df: pd.DataFrame, cyc) -> dict:
    """Real entry closes for each calibration contract, from Alpaca (cached)."""
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    from ai_desk.broker.alpaca import AlpacaPaper
    s = AlpacaPaper().session
    for entry, expiry in cyc:
        if entry < pd.Timestamp("2024-02-05"):
            continue
        key = f"{entry:%Y-%m-%d}"
        if key in cache:
            continue
        spot = float(df.at[entry, "spy"])
        row = {}
        for kind, m in CALIB:
            k = float(round(spot * m))
            sym = occ(expiry, kind, k)
            r = s.get("https://data.alpaca.markets/v1beta1/options/bars",
                      params={"symbols": sym, "timeframe": "1Day", "start": key, "end": key}, timeout=30)
            bars = (r.json().get("bars") or {}).get(sym) or []
            row[f"{kind}{m:.2f}"] = {"strike": k, "close": bars[0]["c"] if bars else None,
                                    "volume": bars[0]["v"] if bars else 0}
        cache[key] = row
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=1))
    return cache


# ---------- pricing ----------
def years(entry, expiry) -> float:
    return max((expiry - entry).days, 1) / 365.0


def calibrate(df, cyc, real) -> tuple[dict, pd.DataFrame]:
    """Implied vol of the real option / VIX, per moneyness (median)."""
    rows = []
    for entry, expiry in cyc:
        key = f"{entry:%Y-%m-%d}"
        if key not in real:
            continue
        spot, vix, r = (float(df.at[entry, c]) for c in ("spy", "vix", "irx"))
        for kind, m in CALIB:
            q = real[key].get(f"{kind}{m:.2f}") or {}
            if not q.get("close"):
                continue
            try:
                iv = bs.implied_vol(kind, q["close"], spot, q["strike"], years(entry, expiry), r / 100, DIV)
            except Exception:
                continue
            if iv and 0.02 < iv < 2:
                rows.append({"entry": entry, "leg": f"{kind}{m:.2f}", "iv": iv, "vix": vix / 100,
                             "ratio": iv / (vix / 100), "volume": q.get("volume", 0)})
    t = pd.DataFrame(rows)
    ratios = t.groupby("leg")["ratio"].median().to_dict() if len(t) else {}
    return ratios, t


def ratio_for(kind: str, m: float, ratios: dict) -> float:
    return ratios.get(f"{kind}{m:.2f}", 1.0)


def opt_price(kind, spot, k, t, vix, rate, ratios, m) -> float:
    vol = max(vix / 100 * ratio_for(kind, m, ratios), 0.03)
    return bs.price(kind, spot, k, t, vol, rate / 100, DIV)


def leg_cost(premium: float, intrinsic_at_expiry: float, share: float) -> float:
    c = max(MIN_COST, share * premium)
    return c + (max(MIN_COST, share * intrinsic_at_expiry) if intrinsic_at_expiry > 0 else 0.0)


# ---------- monthly returns ----------
def month_returns(df, cyc, ratios, cost_share, real=None) -> pd.DataFrame:
    """Return per cycle, per strategy, on the capital set aside (spot per unit).
    real: if given, use the real entry close for each leg (cycles without all legs are skipped)."""
    out = []
    for entry, expiry in cyc:
        spot, vix, rate = (float(df.at[entry, c]) for c in ("spy", "vix", "irx"))
        s_t = float(df.at[expiry, "spy"])
        t = years(entry, expiry)
        tbill = (1 + rate / 100) ** t - 1
        stock_ret = float(df.at[expiry, "spy_adj"] / df.at[entry, "spy_adj"] - 1)
        rec = {"entry": entry, "expiry": expiry, "SPY": stock_ret, "tbill": tbill}
        key = f"{entry:%Y-%m-%d}"
        ok = True
        for name in STRATS:
            pnl = 0.0
            for kind, m, qty in LEGS[name]:
                if real is not None:
                    q = (real.get(key) or {}).get(f"{kind}{m:.2f}") or {}
                    if not q.get("close"):
                        ok = False
                        break
                    k, prem = float(q["strike"]), float(q["close"])
                else:
                    k = spot * m
                    prem = opt_price(kind, spot, k, t, vix, rate, ratios, m)
                intrinsic = max(k - s_t, 0) if kind == "put" else max(s_t - k, 0)
                # sold (qty<0): receive premium, pay intrinsic; bought: the reverse. Costs always paid.
                pnl += -qty * (prem - intrinsic) - abs(qty) * leg_cost(prem, intrinsic, cost_share)
            if not ok:
                break
            base = stock_ret if name in STOCK else tbill
            rec[name] = base + pnl / spot
        if ok:
            out.append(rec)
    return pd.DataFrame(out).set_index("entry")


def stats(r: pd.Series, tb: pd.Series) -> dict:
    r = r.dropna()
    tb = tb.reindex(r.index)
    n_years = len(r) / 12.0
    eq = (1 + r).cumprod()
    ex = r - tb
    sd = ex.std()
    return {"cagr": eq.iloc[-1] ** (1 / n_years) - 1 if n_years > 0 else np.nan,
            "sharpe": ex.mean() / sd * math.sqrt(12) if sd > 0 else np.nan,
            "worst": float((eq / eq.cummax() - 1).min()),
            "worst_month": float(r.min()), "win": float((r > tb).mean()), "n": len(r)}


def year_ret(r: pd.Series, y: int) -> float:
    s = r[r.index.year == y]
    return float((1 + s).prod() - 1) if len(s) else np.nan


def pct(x, d=1):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:+.{d}f}%"


def main():
    df = load_prices()
    cyc = cycles(df.index)
    cyc = [c for c in cyc if c[0] >= pd.Timestamp("1996-01-01")]
    real = fetch_real(df, cyc)
    ratios, calib = calibrate(df, cyc, real)
    lines = ["# Selling SPY options monthly - generated tables", "",
             f"Cycles: {len(cyc)} ({cyc[0][0]:%Y-%m} to {cyc[-1][1]:%Y-%m-%d}). Prices to {df.index[-1]:%Y-%m-%d}.", "",
             "## 1. Real option prices vs the VIX (Alpaca, 2024-2026)", "",
             "| Option | Months | Median implied vol / VIX | Middle half | Median volume |",
             "|---|---|---|---|---|"]
    for leg, g in calib.groupby("leg"):
        lines.append(f"| {leg} | {len(g)} | {g.ratio.median():.2f} | {g.ratio.quantile(.25):.2f}-{g.ratio.quantile(.75):.2f}"
                     f" | {int(g.volume.median())} |")
    # does the VIX overstate what SPY then does? (the 'insurance premium')
    rv = np.log(df.spy_adj).diff().rolling(21).std().shift(-21) * math.sqrt(252)
    vrp = (df.vix / 100 - rv).dropna()
    lines += ["", f"VIX minus the next month's actual SPY volatility, 1996-2026: average {vrp.mean() * 100:+.1f} points, "
              f"positive {(vrp > 0).mean() * 100:.0f}% of days (the insurance premium sellers collect).", ""]

    res = {}
    for cname, cs in COSTS.items():
        res[cname] = month_returns(df, cyc, ratios, cs)
    lines += ["## 2. Simulated 1996-2026 (VIX-based prices, calibrated)", ""]
    halves = {"all": (1996, 2026), "1996-2010": (1996, 2010), "2011-2026": (2011, 2026)}
    verdict = {}
    for cname, m in res.items():
        lines += [f"### Costs: {cname} ({COSTS[cname] * 100:.0f}% of premium per leg)", "",
                  "| Strategy | Return/yr | Sharpe | Sharpe 1996-2010 | Sharpe 2011-2026 | Worst drop | Worst month | 2008 | 2020 | 2022 | Beats T-bills |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for name in ["SPY"] + STRATS:
            r = m[name]
            st = {h: stats(r[(r.index.year >= a) & (r.index.year <= b)], m.tbill) for h, (a, b) in halves.items()}
            lines.append(f"| {name} | {pct(st['all']['cagr'])} | {st['all']['sharpe']:.2f} | {st['1996-2010']['sharpe']:.2f}"
                         f" | {st['2011-2026']['sharpe']:.2f} | {pct(st['all']['worst'], 0)} | {pct(st['all']['worst_month'])}"
                         f" | {pct(year_ret(r, 2008), 0)} | {pct(year_ret(r, 2020), 0)} | {pct(year_ret(r, 2022), 0)}"
                         f" | {st['all']['win'] * 100:.0f}% |")
            if cname == "high" and name != "SPY":
                spy = {h: stats(m.SPY[(m.index.year >= a) & (m.index.year <= b)], m.tbill) for h, (a, b) in halves.items()}
                verdict[name] = all(st[h]["sharpe"] > spy[h]["sharpe"] for h in ("1996-2010", "2011-2026"))
        lines.append("")
    # sensitivity: before 2024 the calibration is assumed. Price every option at the raw VIX (more premium
    # for at-the-money sellers than 2024-26 real prices paid) and re-apply the pass rule at high costs.
    gen = month_returns(df, cyc, {}, COSTS["high"])
    lines += ["### Sensitivity: every option priced at the raw VIX (generous to at-the-money sellers), high costs", "",
              "| Strategy | Return/yr | Sharpe | Sharpe 1996-2010 | Sharpe 2011-2026 | Worst drop | Pass |", "|---|---|---|---|---|---|---|"]
    for name in ["SPY"] + STRATS:
        r = gen[name]
        st = {h: stats(r[(r.index.year >= a) & (r.index.year <= b)], gen.tbill) for h, (a, b) in halves.items()}
        sp = {h: stats(gen.SPY[(gen.index.year >= a) & (gen.index.year <= b)], gen.tbill) for h, (a, b) in halves.items()}
        ok = "-" if name == "SPY" else ("PASS" if all(st[h]["sharpe"] > sp[h]["sharpe"] for h in ("1996-2010", "2011-2026")) else "fail")
        lines.append(f"| {name} | {pct(st['all']['cagr'])} | {st['all']['sharpe']:.2f} | {st['1996-2010']['sharpe']:.2f}"
                     f" | {st['2011-2026']['sharpe']:.2f} | {pct(st['all']['worst'], 0)} | {ok} |")
    lines.append("")
    lines += ["PASS rule (fixed in advance): Sharpe above SPY's in both halves at high costs.", "",
              "| Strategy | Pass |", "|---|---|"] + [f"| {k} | {'PASS' if v else 'fail'} |" for k, v in verdict.items()]

    # real prices 2024-2026
    rl = {c: month_returns(df, cyc, ratios, cs, real=real) for c, cs in COSTS.items()}
    sim = res["low"].reindex(rl["low"].index)
    lines += ["", "## 3. Real Alpaca prices, 2024-2026 (same trades, low costs)", "",
              f"Months with every leg traded: {len(rl['low'])}.", "",
              "| Strategy | Real: return/yr | Real: Sharpe | Real: worst month | Simulated, same months: return/yr | Simulated: Sharpe |",
              "|---|---|---|---|---|---|"]
    for name in ["SPY"] + STRATS:
        a = stats(rl["low"][name], rl["low"].tbill)
        b = stats(sim[name], sim.tbill)
        lines.append(f"| {name} | {pct(a['cagr'])} | {a['sharpe']:.2f} | {pct(a['worst_month'])} | {pct(b['cagr'])} | {b['sharpe']:.2f} |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
