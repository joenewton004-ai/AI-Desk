"""Trading options after a sharp fall in the option's own price (owner's request, 2026-12-29: "look at trading after a
sharp decline in an options contract").

QUESTION: when an option's price has just fallen sharply, does it tend to bounce back (buy it, or keep holding one you
own) or keep falling (sell it, or cut it)? And what makes options fall that fast?

DATA: Alpaca's daily option bars (real trades; Alpaca keeps no historical quotes) for weekly options picked four weeks
before expiry - 2%, 5% and 10% out of the money, calls and puts - on SPY QQQ NVDA TSLA AAPL AMD META AMZN PLTR COIN,
Feb 2024 - Dec 2026, followed every trading day to expiry; raw daily stock bars; 8-K earnings releases (option_spikes).
A new set starts every week, so on any day there are options with 1 to 4 weeks left.

PRICES: each day's VWAP (the average price of that day's trades, weighted by size). It's robust to a single odd trade
and to the last trade landing on the bid or the ask (the 'bid-ask bounce' that makes falls look like they reverse).

EVENT, fixed before running - SHARP DECLINE on day t: the option's VWAP on t is at least 50% below its VWAP on t-1.
  Filters, all known at t's close: VWAP on t-1 at least $0.20 and on t at least $0.05; at least 100 contracts traded on
  t-1 and on t; at least 5 trading days left after t; no stock split during the option's life.
  Check (reported, not needed to pass) - SLIDE: VWAP on t at least 70% below its highest VWAP of the 5 days before.
TRADE: buy at t+1's VWAP + $0.02 a share; sell at the VWAP 3 trading days later - $0.02 (main); also 1 and 5 days and
  to expiry (descriptive). No trade on the exit day -> the next day with trades before expiry, else the expiry value.
  A seller gets the mirror image: sells at VWAP - $0.02, buys back at VWAP + $0.02 (return per $ of premium received).
  Costs are also shown at $0.05 a share.
BASELINE: every other option-day passing the same filters, bought and sold the same way, in the same cell - same stock,
  call or put, distance out of the money at t's close (in the money, 0-3%, 3-6%, 6-10%, 10-15%, 15%+), trading days
  left (5-7, 8-11, 12-15, 16+) and half. Excess = event return - cell average (cells with 20+ baseline days).
PASS RULE (calls and puts together, 3-day hold):
  BUY (bounce): excess > 0 with t >= 2 (standard errors clustered by date) and > 0 in both halves (2024-02 - 2025-06,
  2025-07 - 2026-12), and buying makes money after costs in both halves.
  SELL (keeps falling): excess < 0 with t <= -2 and < 0 in both halves, and selling makes money after costs in both
  halves.
CAUSES (descriptive): Black-Scholes split of each fall into the stock's move, one day of time decay and the change in
  implied volatility (stock and option VWAPs, 4.5% rate); earnings = an 8-K item 2.02 release between t-1's close and
  t's close.

Run: python research/option_drops.py --download   (~9,000 contracts; cached in data/backtest/option_drops.pkl)
     python research/option_drops.py              -> research/output/option_drops.md (+ OPTION_DROPS.md by hand)
"""
from __future__ import annotations

import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import option_spikes as osp  # noqa: E402
import spike_causes as sc  # noqa: E402
from ai_desk.options import black_scholes as bs  # noqa: E402

CACHE = ROOT / "data" / "backtest" / "option_drops.pkl"
OUT = ROOT / "research" / "output" / "option_drops.md"
WEEKS_OUT = 4
DROP, SLIDE, SLIDE_DAYS = 0.50, 0.70, 5
MIN_PREV, MIN_CUR, MIN_VOL, MIN_LEFT = 0.20, 0.05, 100, 5
HOLD, HORIZONS = 3, (1, 3, 5)
SPREAD, SPREAD_HI = osp.SPREAD, 0.05
HALF = sc.HALF
MNY_EDGES = [-np.inf, 0.0, 0.03, 0.06, 0.10, 0.15, np.inf]
MNY_LABELS = ["in the money", "0-3%", "3-6%", "6-10%", "10-15%", "15%+"]
LEFT_EDGES = [5, 8, 12, 16, 1000]
LEFT_LABELS = ["5-7", "8-11", "12-15", "16+"]
CELL = ["under", "side", "mny", "left_bin", "half"]
MIN_CELL = 20
MIN_PREM = 0.01        # a sale must bring in at least a cent a share after costs (else its return per $ is meaningless)
CLOSE = pd.Timedelta(hours=16)


# ---------------- downloads ----------------
def download() -> dict:
    data = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}

    def save():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_bytes(pickle.dumps(data))

    s = osp._session()
    if "stocks" not in data:
        data["stocks"] = sc._bars(s, osp.UNDER, adjustment="raw", cols=("o", "h", "l", "c", "v", "vw"))
        save()
    if "adj" not in data:                             # split-adjusted closes: their ratio to raw closes marks splits
        data["adj"] = {u: f.c for u, f in sc._bars(s, osp.UNDER, adjustment="split").items()}
        save()
    if "contracts" not in data:
        st = data["stocks"]
        idx = st["SPY"].index
        idx = idx[(idx >= pd.Timestamp(osp.START)) & (idx <= pd.Timestamp(osp.END))]
        exps = osp.weekly_expiries(idx)
        jobs = [(u, a, b, float(st[u].at[a, "c"])) for a, b in zip(exps[:-WEEKS_OUT], exps[WEEKS_OUT:])
                for u in osp.UNDER if a in st[u].index]
        print(f"looking up contracts for {len(jobs)} stock-weeks", flush=True)
        with ThreadPoolExecutor(4) as ex:
            picked = list(ex.map(lambda j: osp.pick_contracts(s, *j), jobs))
        data["contracts"] = [c for p in picked for c in p]
        save()
    if "bars" not in data:
        groups: dict = {}
        for c in data["contracts"]:
            groups.setdefault((c["entry"], c["expiry"]), []).append(c["symbol"])
        print(f"daily bars for {len(data['contracts'])} contracts in {len(groups)} groups", flush=True)
        bars: dict = {}
        with ThreadPoolExecutor(4) as ex:
            for res in ex.map(lambda kv: osp.option_bars(s, kv[1], *kv[0]), groups.items()):
                bars.update(res)
        data["bars"] = bars
        save()
    return data


# ---------------- option-days ----------------
def split_inside(raw_close: pd.Series, adj_close: pd.Series) -> bool:
    """True if a stock split took effect during these days: the ratio of raw to split-adjusted closes moves."""
    ratio = (raw_close / adj_close.reindex(raw_close.index)).dropna()
    return bool(len(ratio) and ratio.max() / ratio.min() > 1.02)


def exit_price(vw: np.ndarray, k: int, value: float) -> tuple[float, bool]:
    """What a holder gets k trading days into the path (index n-1 = expiry day): that day's VWAP, else the next day
    with trades before expiry, else the value at expiry. Returns (price, settled at expiry)."""
    n = len(vw)
    for i in range(k, n - 1):
        if np.isfinite(vw[i]) and vw[i] > 0:
            return float(vw[i]), False
    return float(value), True


def option_days(data: dict, earnings: dict) -> pd.DataFrame:
    """One row per option per trading day t that passes the filters - a sharp decline or a baseline day."""
    cal = data["stocks"]["SPY"].index
    rows = []
    for c in data["contracts"]:
        raw = data["bars"].get(c["symbol"])
        if not raw:
            continue
        b = pd.DataFrame(raw)
        b.index = pd.to_datetime(b.t).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        st = data["stocks"][c["under"]]
        days = cal[(cal >= c["entry"]) & (cal <= c["expiry"])]
        close = st.c.reindex(days)
        if close.isna().any() or split_inside(close, data["adj"][c["under"]]):
            continue                                  # a stock split during the option's life (NVDA 10:1, June 2024)
        svw = st.vw.reindex(days).to_numpy(float)
        vw = b.vw.reindex(days).to_numpy(float)
        cl = b.c.reindex(days).to_numpy(float)
        vol = b.v.reindex(days).fillna(0).to_numpy(float)
        k, call = float(c["strike"]), c["side"] == "call"
        s_exp = float(close.iloc[-1])
        value = max(s_exp - k, 0.0) if call else max(k - s_exp, 0.0)
        n = len(days)
        ern = earnings.get(c["under"], [])
        for j in range(1, n):
            left = n - 1 - j
            if left < MIN_LEFT:
                break
            prev, cur, nxt = vw[j - 1], vw[j], vw[j + 1]
            if not (prev >= MIN_PREV and cur >= MIN_CUR and vol[j - 1] >= MIN_VOL and vol[j] >= MIN_VOL and nxt > 0):
                continue                              # NaN (no trades) fails these comparisons too
            t, t0 = days[j], days[j - 1]
            spot = float(close.iloc[j])
            row = {"under": c["under"], "side": c["side"], "start_otm": c["otm"], "strike": k, "symbol": c["symbol"],
                   "expiry": c["expiry"], "t": t, "t_prev": t0, "prev": prev, "cur": cur, "close_t": cl[j],
                   "entry": nxt, "left": left, "otm": k / spot - 1 if call else 1 - k / spot,
                   "r1": cur / prev - 1, "hi5": np.nanmax(vw[max(0, j - SLIDE_DAYS):j]),
                   "s_prev": svw[j - 1], "s_cur": svw[j], "s_entry": svw[j + 1], "s_exit": svw[min(j + 1 + HOLD, n - 1)],
                   "value": value, "worthless": value <= 0,
                   "recovered": bool(np.nanmax(vw[j + 1:]) >= prev) if np.isfinite(vw[j + 1:]).any() else False,
                   "earnings": any(t0 + CLOSE < e <= t + CLOSE for e in ern)}
            for h in HORIZONS:
                row[f"exit{h}"], row[f"atexp{h}"] = exit_price(vw, j + 1 + h, value)
            row["exitx"], row["atexpx"] = value, True
            rows.append(row)
    d = pd.DataFrame(rows)
    d["event"] = d.r1 <= -DROP
    d["slide"] = d.cur <= (1 - SLIDE) * d.hi5
    d["half"] = np.where(d.t < HALF, 1, 2)
    d["mny"] = pd.cut(d.otm, MNY_EDGES, labels=MNY_LABELS, right=False)
    d["left_bin"] = pd.cut(d.left, LEFT_EDGES, labels=LEFT_LABELS, right=False)
    return add_returns(d)


def add_returns(d: pd.DataFrame) -> pd.DataFrame:
    """Buyer: pays VWAP + spread, gets VWAP - spread (or the expiry value). Seller: the mirror, per $ of premium."""
    for tag, sp in (("", SPREAD), ("_hi", SPREAD_HI), ("_gross", 0.0)):     # _gross = before costs
        for h in [*HORIZONS, "x"]:
            px, at = d[f"exit{h}"].to_numpy(float), d[f"atexp{h}"].to_numpy(bool)
            got = np.where(at, px, np.maximum(px - sp, 0.0))
            d[f"buy{h}{tag}"] = got / (d.entry + sp) - 1
            prem = (d.entry - sp).to_numpy(float)
            cost = np.where(at, px, px + sp)
            with np.errstate(divide="ignore", invalid="ignore"):
                d[f"sell{h}{tag}"] = np.where(prem >= MIN_PREM, (prem - cost) / prem, np.nan)
    d["buy_close"] = np.maximum(d.exit3 - np.where(d.atexp3, 0, SPREAD), 0) / (d.close_t + SPREAD) - 1
    return d


def excess(d: pd.DataFrame, flag: str, col: str) -> pd.Series:
    """Flagged rows' return minus the average of the unflagged rows in the same cell (NaN if the cell is thin)."""
    base = d[~d[flag]].groupby(CELL, observed=True)[col].agg(["mean", "count"])
    m = d.loc[d[flag], CELL].join(base, on=CELL)
    return pd.Series(np.where(m["count"] >= MIN_CELL, d.loc[d[flag], col] - m["mean"], np.nan), index=m.index)


def mean_t(x: pd.Series, groups: pd.Series) -> tuple[float, float]:
    """Mean and its t, standard errors clustered by group (one market day moves many options at once)."""
    ok = x.notna()
    e, g = x[ok].to_numpy(float), groups[ok].to_numpy()
    keys = np.unique(g)
    if len(e) < 3 or len(keys) < 3:
        return float("nan"), float("nan")
    m = e.mean()
    v = sum((e[g == k] - m).sum() ** 2 for k in keys) * len(keys) / (len(keys) - 1) / len(e) ** 2
    return float(m), float(m / np.sqrt(v)) if v > 0 else float("nan")


def summary(d: pd.DataFrame, flag: str, h, tag: str = "") -> dict:
    f = d[d[flag]]
    ex = excess(d, flag, f"buy{h}{tag}")
    out = {"n": len(f), "dates": f.t.nunique()}
    out["buy"], out["buy_t"] = mean_t(f[f"buy{h}{tag}"], f.t)
    out["ex"], out["ex_t"] = mean_t(ex, f.t)
    out["sell"], _ = mean_t(f[f"sell{h}{tag}"], f.t)
    out["buy_med"] = f[f"buy{h}{tag}"].median()
    out["up"] = (f[f"buy{h}{tag}"] > 0).mean()
    for half in (1, 2):
        g = f[f.half == half]
        out[f"buy_h{half}"] = g[f"buy{h}{tag}"].mean()
        out[f"sell_h{half}"] = g[f"sell{h}{tag}"].mean()
        out[f"ex_h{half}"] = ex[g.index].mean()
        out[f"n_h{half}"] = len(g)
    out["base_buy"] = d.loc[~d[flag], f"buy{h}{tag}"].mean()
    return out


def passes(r: dict) -> tuple[bool, bool]:
    buy = r["ex_t"] >= 2 and r["ex_h1"] > 0 and r["ex_h2"] > 0 and r["buy_h1"] > 0 and r["buy_h2"] > 0
    sell = r["ex_t"] <= -2 and r["ex_h1"] < 0 and r["ex_h2"] < 0 and r["sell_h1"] > 0 and r["sell_h2"] > 0
    return bool(buy), bool(sell)


# ---------------- causes ----------------
def decompose(r) -> dict:
    """Split a fall into the stock's move, one day of time and the change in implied volatility (Black-Scholes at
    the two days' VWAPs; the VWAP is about mid-day, so a quarter day is added to the time left)."""
    t0 = ((r.expiry - r.t_prev).days + 0.25) / 365
    t1 = ((r.expiry - r.t).days + 0.25) / 365
    nan = {"stock": np.nan, "time": np.nan, "vol": np.nan, "iv0": np.nan, "iv1": np.nan}
    try:
        iv0 = bs.implied_vol(r.side, r.prev, r.s_prev, r.strike, t0, osp.RATE)
        iv1 = bs.implied_vol(r.side, r.cur, r.s_cur, r.strike, t1, osp.RATE)
    except ValueError:
        return nan
    if iv0 < 1e-3 or iv1 < 1e-3:
        return nan                                    # a price below what the stock allowed: VWAP timing mismatch
    p0 = bs.price(r.side, r.s_prev, r.strike, t0, iv0, osp.RATE)
    a = bs.price(r.side, r.s_cur, r.strike, t0, iv0, osp.RATE)
    b = bs.price(r.side, r.s_cur, r.strike, t1, iv0, osp.RATE)
    c = bs.price(r.side, r.s_cur, r.strike, t1, iv1, osp.RATE)
    return {"stock": a - p0, "time": b - a, "vol": c - b, "iv0": iv0, "iv1": iv1}


def causes(ev: pd.DataFrame) -> pd.DataFrame:
    parts = pd.DataFrame([decompose(r) for r in ev.itertuples()], index=ev.index)
    ev = ev.join(parts)
    split = ev[["stock", "time", "vol"]]
    ok = split.notna().all(axis=1)
    main = pd.Series("unexplained", index=ev.index)
    main[ok] = split[ok].idxmin(axis=1)               # the part that took the most off the price
    ev["cause"] = main.map({"stock": "the stock moved against it", "time": "time decay",
                            "vol": "implied volatility fell", "unexplained": "price mismatch (unexplained)"})
    ev.loc[ev.earnings, "cause"] = "earnings (volatility crush and/or the move)"
    ev["stock_move"] = (ev.s_cur / ev.s_prev - 1) * np.where(ev.side == "call", 1, -1)   # + = in the option's favour
    ev["stock_after"] = (ev.s_exit / ev.s_entry - 1) * np.where(ev.side == "call", 1, -1)
    return ev


# ---------------- report ----------------
def _p(x, d=0):
    return "-" if pd.isna(x) else f"{x * 100:+.{d}f}%"


def _r(x, d=0):
    return "-" if pd.isna(x) else f"{x * 100:.{d}f}%"


def write(d: pd.DataFrame, ev: pd.DataFrame, main: dict, slide: dict, hi: dict, hor: dict, groups: dict,
          top: pd.DataFrame, gross: dict) -> str:
    L = []
    a = L.append
    buy_ok, sell_ok = passes(main)
    a("# Trading options after a sharp fall in the option's price (generated)")
    a("")
    a(f"Weekly options picked 4 weeks before expiry (2/5/10% out of the money, calls and puts) on {', '.join(osp.UNDER)}, "
      f"{osp.START} to {osp.END}, followed daily to expiry: {d.symbol.nunique():,} options, {len(d):,} option-days that "
      f"pass the filters (VWAP the day before >= ${MIN_PREV:.2f}, {MIN_VOL}+ contracts traded both days, "
      f"{MIN_LEFT}+ trading days left). Prices = each day's VWAP (Alpaca trades; no quotes).")
    a("")
    a(f"SHARP DECLINE = VWAP down {DROP:.0%}+ from the day before: {main['n']:,} cases on {main['dates']} trading days "
      f"({d.event.mean() * 100:.1f}% of option-days; {main['n_h1']:,} in the first half, {main['n_h2']:,} in the second).")
    a("")
    a("## The test (rules fixed before running)")
    a("")
    a(f"Buy at the next day's VWAP + ${SPREAD:.2f}, sell {HOLD} trading days later at the VWAP - ${SPREAD:.2f}. Excess = "
      f"vs other options of the same stock, type, distance from the stock price and days left, same half.")
    a("")
    a("| Version | Cases | Buying: average return (t) | Median | Made money | 1st / 2nd half | Excess vs similar "
      "options (t) | Excess 1st / 2nd half | Selling: average return, 1st / 2nd half | Buy passes? | Sell passes? |")
    a("|---|---|---|---|---|---|---|---|---|---|---|")
    for label, r in ((f"Sharp decline ({DROP:.0%}+ in a day)", main),
                     (f"Slide check ({SLIDE:.0%}+ below the 5-day high)", slide),
                     (f"Sharp decline, ${SPREAD_HI:.2f} a share costs", hi)):
        b, s = passes(r)
        a(f"| {label} | {r['n']:,} | {_p(r['buy'])} ({r['buy_t']:.1f}) | {_p(r['buy_med'])} | {_r(r['up'])} | "
          f"{_p(r['buy_h1'])} / {_p(r['buy_h2'])} | {_p(r['ex'])} ({r['ex_t']:.1f}) | {_p(r['ex_h1'])} / "
          f"{_p(r['ex_h2'])} | {_p(r['sell'])}: {_p(r['sell_h1'])} / {_p(r['sell_h2'])} | "
          f"{'**yes**' if b else 'no'} | {'**yes**' if s else 'no'} |")
    a("")
    a(f"Main result: buy (bounce) {'PASSES' if buy_ok else 'fails'}; sell (keeps falling) "
      f"{'PASSES' if sell_ok else 'fails'}. All option-days in the baseline: buying for {HOLD} days averaged "
      f"{_p(main['base_buy'])}.")
    a("")
    a("## Holding longer (descriptive)")
    a("")
    a("| Hold | Buying after a sharp decline | Excess vs similar options (t) | Excess 1st / 2nd half | Selling: average, "
      "1st / 2nd half | All other option-days, buying |")
    a("|---|---|---|---|---|---|")
    for h, r in hor.items():
        lab = "to expiry" if h == "x" else f"{h} day{'s' if h != 1 else ''}"
        a(f"| {lab} | {_p(r['buy'])} (median {_p(r['buy_med'])}) | {_p(r['ex'])} ({r['ex_t']:.1f}) | {_p(r['ex_h1'])} / "
          f"{_p(r['ex_h2'])} | {_p(r['sell'])}: {_p(r['sell_h1'])} / {_p(r['sell_h2'])} | {_p(r['base_buy'])} |")
    a("")
    a("Before costs, vs similar options (costs are a bigger slice of a cheap option, so part of the gap above is "
      "costs): " + "; ".join(f"{h} day{'s' if h != 1 else ''} {_p(r['ex'], 1)} (t {r['ex_t']:.1f})"
                             for h, r in gross.items()) + ".")
    a("")
    a(f"Bought at the last trade of the drop day instead (close + ${SPREAD:.2f}, same exit): average "
      f"{_p(ev.buy_close.mean())}, median {_p(ev.buy_close.median())}.")
    a("")
    a("## Why buying and selling both lose")
    a("")
    base = d[~d.event]
    a(f"- Price after the fall: median ${ev.entry.median():.2f}; {_r((ev.entry < 0.25).mean())} under $0.25 and "
      f"{_r((ev.entry < 0.10).mean())} under $0.10 (other option-days: median ${base.entry.median():.2f}). "
      f"${SPREAD:.2f} a share each way is a big slice of a cheap option.")
    raw = ev[f"exit{HOLD}"] / ev.entry - 1
    a(f"- Before costs the price fell another {_p(-raw.mean())[1:]} on average over {HOLD} days (median "
      f"{_p(raw.median())}); other option-days {_p((base[f'exit{HOLD}'] / base.entry - 1).mean())}.")
    big = ev[f"buy{HOLD}"] >= 4                       # the option was worth 5x+ what was paid
    a(f"- Selling for {HOLD} days won {_r((ev[f'sell{HOLD}'] > 0).mean())} of the time (median "
      f"{_p(ev[f'sell{HOLD}'].median())} of the premium) but averaged {_p(ev[f'sell{HOLD}'].mean())}: the "
      f"{_r(big.mean(), 1)} of cases that rebounded 5x or more wipe out the many small wins (without them, selling "
      f"averaged {_p(ev.loc[~big, f'sell{HOLD}'].mean())}).")
    paid = (ev.entry + SPREAD).sum()
    got = np.where(ev[f"atexp{HOLD}"], ev[f"exit{HOLD}"], np.maximum(ev[f"exit{HOLD}"] - SPREAD, 0)).sum()
    prem = (ev.entry - SPREAD).where(ev.entry - SPREAD >= MIN_PREM, 0.0)
    cost = np.where(ev[f"atexp{HOLD}"], ev[f"exit{HOLD}"], ev[f"exit{HOLD}"] + SPREAD)
    a(f"- One contract of each (weighting by price, so cheap options count less): buying {_p(got / paid - 1, 1)}, "
      f"selling {_p(((prem - cost)[prem > 0]).sum() / prem.sum(), 1)}.")
    a("")
    a("## What happened next")
    a("")
    a(f"- Got back to the price of the day before the fall (VWAP) at some point before expiry: {_r(ev.recovered.mean())}.")
    a(f"- Expired worthless: {_r(ev.worthless.mean())}. Held to expiry from the next day: average {_p(ev.buyx.mean())}, "
      f"median {_p(ev.buyx.median())}.")
    a(f"- The stock over the {HOLD} days after buying, in the option's favour: average {_p(ev.stock_after.mean(), 2)}, "
      f"median {_p(ev.stock_after.median(), 2)} (the move on the drop day itself: median {_p(ev.stock_move.median(), 1)}).")
    a("")
    for title, (col, g) in groups.items():
        a(f"### By {title}")
        a("")
        a(f"| {title.capitalize()} | Cases | Share | Buying for {HOLD} days | Excess vs similar options (t) | "
          f"Back to the pre-fall price | Expired worthless |")
        a("|---|---|---|---|---|---|---|")
        for key, r in g.iterrows():
            a(f"| {key} | {int(r.n):,} | {_r(r.share)} | {_p(r.buy)} | {_p(r.ex)} ({r.ex_t:.1f}) | {_r(r.recovered)} | "
              f"{_r(r.worthless)} |")
        a("")
    parts = ev[["stock", "time", "vol"]].dropna()
    tot = parts.sum(axis=1)
    if len(parts):
        a(f"Where the fall came from (Black-Scholes split, {len(parts):,} cases where both days' prices fit the model): "
          f"the stock's move {parts.stock.sum() / tot.sum() * 100:.0f}%, implied volatility "
          f"{parts.vol.sum() / tot.sum() * 100:.0f}%, one day of time decay {parts.time.sum() / tot.sum() * 100:.0f}%. "
          f"Implied volatility the day before vs the drop day (median): {ev.iv0.median() * 100:.0f}% -> "
          f"{ev.iv1.median() * 100:.0f}%.")
        a("")
    a("## The ten biggest rebounds (hindsight - not a rule)")
    a("")
    a("| Drop day | Option | Fell | Bought at | 3 days later | To expiry | Cause |")
    a("|---|---|---|---|---|---|---|")
    for r in top.itertuples():
        a(f"| {r.t:%Y-%m-%d} | {r.under} {r.strike:g} {r.side} to {r.expiry:%Y-%m-%d} | {_p(r.r1)} | ${r.entry:.2f} | "
          f"{_p(r.buy3)} | {_p(r.buyx)} | {r.cause} |")
    a("")
    return "\n".join(L)


def group_table(ev: pd.DataFrame, d: pd.DataFrame, by: str) -> pd.DataFrame:
    ex = excess(d, "event", f"buy{HOLD}")
    rows = {}
    for key, g in ev.groupby(by, observed=True):
        m, t = mean_t(ex[g.index], g.t)
        rows[key] = {"n": len(g), "share": len(g) / len(ev), "buy": g[f"buy{HOLD}"].mean(), "ex": m, "ex_t": t,
                     "recovered": g.recovered.mean(), "worthless": g.worthless.mean()}
    return pd.DataFrame(rows).T


def main():
    if "--download" in sys.argv:
        download()
        return
    data = pickle.loads(CACHE.read_bytes())
    earnings = osp.download()["earnings"]
    d = option_days(data, earnings)
    ev = causes(d[d.event].copy())
    main_r = summary(d, "event", HOLD)
    slide_r = summary(d, "slide", HOLD)
    hi_r = summary(d, "event", HOLD, "_hi")
    hor = {h: summary(d, "event", h) for h in [*HORIZONS, "x"]}
    ev["type"] = ev.side.map({"call": "calls", "put": "puts"})
    groups = {"type": ("type", group_table(ev, d, "type")),
              "cause": ("cause", group_table(ev, d, "cause")),
              "distance out of the money on the drop day": ("mny", group_table(ev, d, "mny")),
              "trading days left": ("left_bin", group_table(ev, d, "left_bin"))}
    top = ev.sort_values("buy3", ascending=False).head(10)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    gross = {h: summary(d, "event", h, "_gross") for h in HORIZONS}
    OUT.write_text(write(d, ev, main_r, slide_r, hi_r, hor, groups, top, gross))
    pd.set_option("display.width", 250)
    for name, r in (("sharp decline", main_r), ("slide", slide_r), ("costs $0.05", hi_r)):
        print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, passes(r))
    for h, r in hor.items():
        print("hold", h, {k: round(r[k], 3) for k in ("buy", "buy_med", "ex", "ex_t", "sell", "base_buy")})
    for title, (_, g) in groups.items():
        print(title)
        print(g.round(3).to_string())
    print("wrote", OUT)


if __name__ == "__main__":
    main()
