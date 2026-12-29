"""What makes an option contract spike 10x, 50x, 100x?  (owner's question, 2026-12-29)

Real expired WEEKLY options from Alpaca (daily bars, Feb 2024 - Dec 2026) on 10 popular names:
  SPY QQQ NVDA TSLA AAPL AMD META AMZN PLTR COIN   (chosen because they're the Reddit favourites - hindsight)
Every week, at the close of one weekly expiry, "buy" the calls and puts expiring at the next one
(about 5 trading days), 2%, 5% and 10% out of the money. Record:
  entry      = the option's last trade on the entry day (Alpaca daily close; trades, not quotes)
  at expiry  = its value at expiry from the stock's close (in the money part only)
  best       = the highest trade before expiry (hindsight: nobody sells exactly at the top)
Then: how often 5x/10x happens, what buying all of them returns, and what the big winners had in
common - the stock's move measured against what the option price expected (implied volatility), and
whether an earnings release (SEC 8-K item 2.02) fell inside the week.

Run: python research/option_spikes.py -> research/output/option_spikes.md (+ OPTION_SPIKES.md by hand)
Downloads are cached in data/backtest/option_spikes.pkl (~10-15 minutes the first time).
"""
from __future__ import annotations

import math
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai_desk.options import black_scholes as bs  # noqa: E402

UNDER = ["SPY", "QQQ", "NVDA", "TSLA", "AAPL", "AMD", "META", "AMZN", "PLTR", "COIN"]
CIKS = {"NVDA": 1045810, "TSLA": 1318605, "AAPL": 320193, "AMD": 2488, "META": 1326801,
        "AMZN": 1018724, "PLTR": 1321655, "COIN": 1679788}
OTM = [0.02, 0.05, 0.10]
START, END = "2024-02-01", "2026-12-28"       # END = last full trading day
CACHE = ROOT / "data" / "backtest" / "option_spikes.pkl"
OUT = ROOT / "research" / "output" / "option_spikes.md"
DATA = "https://data.alpaca.markets"
TRADE = "https://paper-api.alpaca.markets"
RATE = 0.045
SPREAD = 0.02      # paying about $0.02 a share above the last trade (half a typical bid-ask spread)


def _session():
    from ai_desk.broker.alpaca import AlpacaPaper
    return AlpacaPaper().session


def _get(s, url, params):
    import time
    for i in range(6):
        r = s.get(url, params=params, timeout=60)
        if r.status_code == 429:
            time.sleep(2 + 3 * i)
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def stock_bars(s) -> dict[str, pd.DataFrame]:
    """Raw (not split-adjusted) daily bars, so strikes match the prices of the day."""
    out = {}
    for u in UNDER:
        rows, tok = [], None
        while True:
            p = {"symbols": u, "timeframe": "1Day", "start": START, "end": END, "adjustment": "raw",
                 "feed": "sip", "limit": 10000}
            if tok:
                p["page_token"] = tok
            j = _get(s, f"{DATA}/v2/stocks/bars", p)
            rows += (j.get("bars") or {}).get(u, [])
            tok = j.get("next_page_token")
            if not tok:
                break
        df = pd.DataFrame(rows)
        df.index = pd.to_datetime(df.t).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        out[u] = df[["o", "h", "l", "c", "v"]]
    return out


def weekly_expiries(idx: pd.DatetimeIndex) -> list[pd.Timestamp]:
    """Last trading day of each week (Friday, or Thursday when Friday is a holiday)."""
    s = pd.Series(idx, index=idx)
    return list(s.groupby(idx.to_period("W-FRI")).max())


def nearest(strikes: list[float], target: float) -> float | None:
    return min(strikes, key=lambda k: abs(k - target)) if strikes else None


def pick_contracts(s, u, entry, expiry, spot) -> list[dict]:
    p = {"underlying_symbols": u, "expiration_date": f"{expiry:%Y-%m-%d}", "status": "inactive",
         "strike_price_gte": round(spot * 0.85, 2), "strike_price_lte": round(spot * 1.15, 2), "limit": 10000}
    j = _get(s, f"{TRADE}/v2/options/contracts", p)
    cs = [c for c in j.get("option_contracts", []) if c.get("root_symbol") == u]
    out = []
    for side in ("call", "put"):
        ks = sorted({float(c["strike_price"]) for c in cs if c["type"] == side})
        for m in OTM:
            k = nearest(ks, spot * (1 + m) if side == "call" else spot * (1 - m))
            if k is None or abs(k / spot - (1 + m if side == "call" else 1 - m)) > 0.015:
                continue
            sym = next(c["symbol"] for c in cs if c["type"] == side and float(c["strike_price"]) == k)
            out.append({"under": u, "side": side, "otm": m, "strike": k, "symbol": sym,
                        "entry": entry, "expiry": expiry, "spot": spot})
    return out


def option_bars(s, symbols, start, end) -> dict[str, list]:
    res, tok = {}, None
    for i in range(0, len(symbols), 100):
        chunk = symbols[i:i + 100]
        tok = None
        while True:
            p = {"symbols": ",".join(chunk), "timeframe": "1Day", "start": f"{start:%Y-%m-%d}",
                 "end": f"{end:%Y-%m-%d}", "limit": 10000}
            if tok:
                p["page_token"] = tok
            j = _get(s, f"{DATA}/v1beta1/options/bars", p)
            for k, v in (j.get("bars") or {}).items():
                res.setdefault(k, []).extend(v)
            tok = j.get("next_page_token")
            if not tok:
                break
    return res


def filings_8k(cik: int, since: str = "2023-01-01") -> pd.DataFrame:
    """All 8-K filings since `since`: the submissions file's 'recent' block plus its older pages when 'recent'
    doesn't reach back that far (Meta's 'recent' starts in July 2024)."""
    from ai_desk.fundamentals import edgar
    j = edgar._get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
    blocks = [j["filings"]["recent"]]
    for extra in j["filings"].get("files", []):
        if extra.get("filingTo", "9999") >= since:
            blocks.append(edgar._get(f"https://data.sec.gov/submissions/{extra['name']}").json())
    rows = []
    for f in blocks:
        for form, items, acc, fd in zip(f["form"], f["items"], f["acceptanceDateTime"], f["filingDate"]):
            if form.startswith("8-K") and fd >= since:
                t = pd.Timestamp(acc).tz_convert("America/New_York").tz_localize(None)
                rows.append({"form": form, "items": items or "", "accepted": t, "filed": pd.Timestamp(fd)})
    return pd.DataFrame(rows).drop_duplicates().sort_values("accepted").reset_index(drop=True)


def earnings_dates() -> dict[str, list[pd.Timestamp]]:
    """Earnings releases = 8-K item 2.02, by acceptance time in New York (after 4pm counts as the next session)."""
    out = {}
    for u, cik in CIKS.items():
        f = filings_8k(cik)
        out[u] = sorted(f.loc[f["items"].str.contains("2.02", regex=False), "accepted"])
    return out


def download():
    if CACHE.exists():
        data = pickle.loads(CACHE.read_bytes())
        if data.get("earnings_v") != 2:            # v2: older SEC pages read too (Meta's before July 2024)
            data["earnings"], data["earnings_v"] = earnings_dates(), 2
            CACHE.write_bytes(pickle.dumps(data))
        return data
    s = _session()
    stocks = stock_bars(s)
    idx = stocks["SPY"].index
    exps = weekly_expiries(idx)
    jobs = []
    for a, b in zip(exps[:-1], exps[1:]):
        for u in UNDER:
            if a in stocks[u].index:
                jobs.append((u, a, b, float(stocks[u].at[a, "c"])))
    with ThreadPoolExecutor(4) as ex:
        picked = list(ex.map(lambda j: pick_contracts(s, *j), jobs))
    contracts = [c for p in picked for c in p]
    by_week: dict = {}
    for c in contracts:
        by_week.setdefault((c["entry"], c["expiry"]), []).append(c["symbol"])
    bars = {}
    with ThreadPoolExecutor(4) as ex:
        for res in ex.map(lambda kv: option_bars(s, kv[1], *kv[0]), by_week.items()):
            bars.update(res)
    data = {"stocks": stocks, "contracts": contracts, "bars": bars, "earnings": earnings_dates(), "earnings_v": 2}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(pickle.dumps(data))
    return data


def measure(data) -> pd.DataFrame:
    rows = []
    for c in data["contracts"]:
        b = pd.DataFrame(data["bars"].get(c["symbol"], []))
        if b.empty:
            continue
        b.index = pd.to_datetime(b.t).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        if c["entry"] not in b.index:
            continue                              # no trade on the entry day: you couldn't have bought it there
        px = float(b.at[c["entry"], "c"])
        if px <= 0:
            continue
        later = b[b.index > c["entry"]]
        st = data["stocks"][c["under"]]
        # bad prints: Alpaca's history has days where unrelated contracts all 'trade' at the same price (e.g. $9.10 on
        # 2024-06-07). Drop a day's high above what the stock allowed that day: in-the-money part at the stock's
        # high/low plus max(5x the price paid, $1) of time value.
        if len(later):
            sh = st.h.reindex(later.index)
            sl = st.l.reindex(later.index)
            itm = (sh - c["strike"]).clip(lower=0) if c["side"] == "call" else (c["strike"] - sl).clip(lower=0)
            later = later[later.h <= itm.fillna(0) + max(5 * px, 1.0)]
        s_exp = float(st.at[c["expiry"], "c"])
        week = st[(st.index > c["entry"]) & (st.index <= c["expiry"])]
        span = st.c[(st.index >= c["entry"]) & (st.index <= c["expiry"])]
        if ((span / span.shift(1)).dropna().between(0.5, 2.0) == False).any():  # noqa: E712
            continue                              # a stock split inside the week (NVDA 10:1, June 2024)
        val = max(s_exp - c["strike"], 0) if c["side"] == "call" else max(c["strike"] - s_exp, 0)
        t = max((c["expiry"] - c["entry"]).days, 1) / 365
        try:
            iv = bs.implied_vol(c["side"], px, c["spot"], c["strike"], t, RATE, 0.0)
        except ValueError:
            iv = np.nan
        move = s_exp / c["spot"] - 1
        ern = [e for e in data["earnings"].get(c["under"], [])
               if (e.normalize() > c["entry"] or (e.normalize() == c["entry"] and e.hour >= 16))
               and (e.normalize() < c["expiry"] or (e.normalize() == c["expiry"] and e.hour < 9))]
        rows.append({**{k: c[k] for k in ("under", "side", "otm", "strike", "symbol", "entry", "expiry", "spot")},
                     "price": px, "volume": int(b.at[c["entry"], "v"]),
                     "best": float(later.h.max()) if len(later) else px, "value": val,
                     "mult": val / px, "best_mult": (float(later.h.max()) if len(later) else px) / px,
                     "move": move, "best_move": (week.h.max() / c["spot"] - 1) if c["side"] == "call" and len(week)
                     else (week.l.min() / c["spot"] - 1 if len(week) else 0.0),
                     "iv": iv, "z": math.log(s_exp / c["spot"]) / (iv * math.sqrt(t)) if iv and iv > 0.01 else np.nan,
                     "earnings": bool(ern)})
    return pd.DataFrame(rows)


def capped(r: pd.DataFrame, target: float) -> pd.Series:
    """Sell at `target` x if the high ever touched it (optimistic fill), else hold to expiry."""
    return np.where(r.best_mult >= target, target, r.mult) - 1


def table(g: pd.DataFrame) -> dict:
    return {"n": len(g), "avg": (g.mult - 1).mean(), "avg_cost": (g.value / (g.price + SPREAD) - 1).mean(), "median": (g.mult - 1).median(),
            "zero": (g.value <= 0).mean(), "x5": (g.mult >= 5).mean(), "x10": (g.mult >= 10).mean(),
            "touch10": (g.best_mult >= 10).mean(), "sell10": capped(g, 10).mean(), "sell3": capped(g, 3).mean()}


def pct(x, d=0):
    return "-" if pd.isna(x) else f"{x * 100:+.{d}f}%"


def share(x, d=1):
    return "-" if pd.isna(x) else f"{x * 100:.{d}f}%"


def main():
    data = download()
    r = measure(data)
    L = ["# What makes options spike - generated tables", "",
         f"{len(r):,} real weekly contracts bought at the close of the previous expiry, "
         f"{r.entry.min():%Y-%m-%d} to {r.expiry.max():%Y-%m-%d}; {r.under.nunique()} names.", "",
         "## 1. Buying every contract (held to expiry)", "",
         "| Side | Out of the money | Contracts | Average return | After $0.02 spread | Median | Expire worthless | 5x+ at expiry | 10x+ at expiry | Touched 10x | Sell at 10x if touched | Sell at 3x if touched |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (side, m), g in r.groupby(["side", "otm"]):
        t = table(g)
        L.append(f"| {side} | {m * 100:.0f}% | {t['n']} | {pct(t['avg'])} | {pct(t['avg_cost'])} | {pct(t['median'])} | {share(t['zero'], 0)} | "
                 f"{share(t['x5'])} | {share(t['x10'])} | {share(t['touch10'])} | {pct(t['sell10'])} | {pct(t['sell3'])} |")
    t = table(r)
    L += [f"| all | all | {t['n']} | {pct(t['avg'])} | {pct(t['avg_cost'])} | {pct(t['median'])} | {share(t['zero'], 0)} | {share(t['x5'])} | "
          f"{share(t['x10'])} | {share(t['touch10'])} | {pct(t['sell10'])} | {pct(t['sell3'])} |", ""]

    L += ["## 2. By name (all sides and strikes)", "",
          "| Name | Contracts | Average return | 10x+ at expiry | Touched 10x | Earnings weeks |", "|---|---|---|---|---|---|"]
    for u, g in r.groupby("under"):
        t = table(g)
        L.append(f"| {u} | {t['n']} | {pct(t['avg'])} | {share(t['x10'])} | {share(t['touch10'])} | {share(g.earnings.mean(), 0)} |")

    L += ["", "## 3. By entry price (the cheap 'lottery tickets')", "",
          "| Price paid per share | Contracts | Average return | After $0.02 spread | Expire worthless | 10x+ at expiry | Touched 10x |", "|---|---|---|---|---|---|---|"]
    r["bucket"] = pd.cut(r.price, [0, 0.10, 0.25, 1, 3, 1e9], labels=["under $0.10", "$0.10-0.25", "$0.25-1", "$1-3", "over $3"])
    for bkt, g in r.groupby("bucket", observed=True):
        t = table(g)
        L.append(f"| {bkt} | {t['n']} | {pct(t['avg'])} | {pct(t['avg_cost'])} | {share(t['zero'], 0)} | {share(t['x10'])} | {share(t['touch10'])} |")

    big = r[r.mult >= 10]
    rest = r[r.mult < 10]
    L += ["", "## 4. What the 10x+ winners had in common", "",
          "| | 10x+ at expiry | All other contracts |", "|---|---|---|",
          f"| Contracts | {len(big)} | {len(rest)} |",
          f"| Earnings release inside the week | {share(big.earnings.mean(), 0)} | {share(rest.earnings.mean(), 0)} |",
          f"| Median price paid | ${big.price.median():.2f} | ${rest.price.median():.2f} |",
          f"| Median stock move (in the option's direction) | {pct((big.move * np.where(big.side == 'call', 1, -1)).median(), 1)} | "
          f"{pct((rest.move * np.where(rest.side == 'call', 1, -1)).median(), 1)} |",
          f"| Median move vs what the price expected (z, standard deviations) | {big.z.abs().median():.1f} | {rest.z.abs().median():.1f} |",
          f"| 5-10% out of the money | {share((big.otm >= 0.05).mean(), 0)} | {share((rest.otm >= 0.05).mean(), 0)} |",
          f"| Calls | {share((big.side == 'call').mean(), 0)} | {share((rest.side == 'call').mean(), 0)} |", ""]
    # how often does the stock move 2+ / 3+ standard deviations in a week, vs a normal bell curve?
    atm = r[(r.otm == 0.02) & (r.side == "call")].dropna(subset=["z"])
    L += [f"Weekly stock moves vs the move priced in (2%-out-of-the-money call's implied volatility, {len(atm)} name-weeks):",
          f"beyond 2 standard deviations {share((atm.z.abs() > 2).mean())} (a bell curve says 4.6%), beyond 3 "
          f"{share((atm.z.abs() > 3).mean())} (bell curve 0.3%). Earnings weeks: beyond 2 = "
          f"{share((atm[atm.earnings].z.abs() > 2).mean())}; other weeks {share((atm[~atm.earnings].z.abs() > 2).mean())}.", ""]

    top = r.sort_values("mult", ascending=False).head(25)
    L += ["## 5. The 25 biggest winners at expiry", "",
          "| Contract | Bought | Paid | Worth at expiry | Multiple | Stock move | Moved (sd) | Earnings week | Contracts traded that day |",
          "|---|---|---|---|---|---|---|---|---|"]
    for _, x in top.iterrows():
        L.append(f"| {x.under} {x.expiry:%Y-%m-%d} {x.strike:g} {x.side} | {x.entry:%Y-%m-%d} | ${x.price:.2f} | ${x.value:.2f} | "
                 f"{x.mult:.0f}x | {pct(x.move, 1)} | {x.z:+.1f} | {'yes' if x.earnings else 'no'} | {x.volume:,} |")
    topb = r.sort_values("best_mult", ascending=False).head(10)
    L += ["", "## 6. The 10 biggest spikes at their best price during the week (hindsight top)", "",
          "| Contract | Paid | Best trade | Multiple at best | Worth at expiry | Earnings week |", "|---|---|---|---|---|---|"]
    for _, x in topb.iterrows():
        L.append(f"| {x.under} {x.expiry:%Y-%m-%d} {x.strike:g} {x.side} | ${x.price:.2f} | ${x.best:.2f} | {x.best_mult:.0f}x | "
                 f"${x.value:.2f} | {'yes' if x.earnings else 'no'} |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
