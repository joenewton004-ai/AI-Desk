"""Buying last year's best-performing S&P 500 stock each January (owner's request, 2026-12-31: "Test the performance of
buying the best performing stock of the previous year In January from the s&p500").

NO MEMBERSHIP LIST: historical S&P 500 member lists aren't available in this environment, so the universe is rebuilt at
each year-end from SEC filings as a stand-in (UNIVERSE below). Next to it, the stocks the press reported as the S&P
500's best performer each year (research/sp500_winners.csv, one dated source per year) are tested the same way.

UNIVERSE at the last close of year Y (Y = 2010 ... 2025), fixed before running:
  - US companies that file 10-Ks: they report a public float on the 10-K cover (dei:EntityPublicFloat); foreign
    20-F/40-F filers don't, so they drop out (the S&P 500 holds US companies).
  - size = the latest public float dated from July 1 of Y-2 to June 30 of Y, times the price change from that date to
    the last close of Y. (A June 30 float is published in the next 10-K, but it only counts shares that were public by
    then - a size estimate, not a return.) Top 500 by size.
  - needs prices at the last close of Y-1 and of Y (a full year's return). Funds and trusts (SIC 6221/6189/6722/6726,
    ETF-style names) and partnerships (names ending L.P./LP) are left out, as the index leaves them out.
  - SURVIVORS ONLY: prices come from Yahoo under today's tickers, so companies bought out or bankrupt since then are
    missing (counted per year in the report). Yahoo has also lost some listed companies' history (e.g. Roku):
    Alpaca's daily bars fill those from 2016 (alpaca_fill, added after the first runs).
  DATA CHECKS (added after the first run, which picked companies with SEC reporting errors - e.g. MGT Capital's 2017
    float tagged as $47.6 billion instead of ~$47.6 million - and a bankruptcy price splice; the pass rule is unchanged):
    a year's dollar volume below 10% of the estimated size means the float was tagged 1,000x (or 1,000,000x - e.g.
    Qualcomm, Newmont) too big: the size is divided by 1,000 (at most twice) until the trading fits (S&P asks 75% of
    new members; real companies are far above 10%); and the price may not have risen more than 10-fold from the float
    date to the year-end (the float can't size it - e.g. Oasis/Chord Energy's old and new shares joined across its 2020
    bankruptcy).
  CHECK universe (S&P's profit rule for new members): the same, only companies whose last fiscal year reported by then
    (SEC frames CY{Y-1}: NetIncomeLoss, else ProfitLoss) made money; unknown counts as profitable.
RULE: rank by total return over year Y (last close of Y-1 -> last close of Y, dividends included); buy the #1 at the
  first open of January Y+1; hold to the last close of December Y+1 (2026: to the 2026-12-31 close);
  repeat. Costs 0.05% each way (also 0.20%).
  Descriptive: top 5 and top 10 (equal weight); holding only January, 3 or 6 months; the check universe; the press list.
BENCHMARKS: SPY (total return, same dates) and the equal-weight universe (same survivors bias - the fair comparison).
PASS RULE (main universe, #1 pick, 12-month hold, 0.05% costs): its yearly return minus the equal-weight universe's
  averages > 0 with t >= 2 (16 years, 2011-2026), > 0 in both halves (2011-2018, 2019-2026), and its compound return
  beats SPY's.

Run: python research/sp500_winner.py --download   (SEC frames + filing headers + Yahoo daily prices, ~15 min;
     cached in data/backtest/sp500_winner.pkl)
     python research/sp500_winner.py              -> research/output/sp500_winner.md
"""
from __future__ import annotations

import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai_desk.fundamentals import edgar  # noqa: E402
from ai_desk.fundamentals.yahoo import with_retry  # noqa: E402

CACHE = ROOT / "data" / "backtest" / "sp500_winner.pkl"
OUT = ROOT / "research" / "output" / "sp500_winner.md"
PRESS = ROOT / "research" / "sp500_winners.csv"
FIRST_RANK, LAST_RANK = 2010, 2025          # ranking years; held the year after
END = "2026-12-31"                          # Yahoo's end is exclusive: the downloads' last bar is 2026-12-30
ALPACA_END = "2026-12-30T21:00:00Z"         # the same last bar (Alpaca refuses recent SIP data on the free plan)
LAST_BAR = "2026-12-31"                     # the year's final close, added afterwards by finish_year()
# S&P 500 membership of the names near the top of the 2026 ranking, checked 2026-12-31 against S&P Dow Jones Indices
# announcements (press.spglobal.com) - the stand-in isn't the index. Only these were checked.
NOT_IN_SP500_2026 = {"GKOS": "moved up to the S&P MidCap 400, not the S&P 500 (S&P DJI, 2026-10-30)"}
JOINED_SP500_2026 = {"BE": "2026-09-21", "OKTA": "2026-11-04", "SN": "2026-12-02"}
TOP = 500
MIN_FLOAT = 1e9                             # candidates: a $1B+ public float at some point (the 500th is far bigger)
COST, COST_HI = 0.0005, 0.0020
HALF = 2019                                 # hold years 2011-2018 | 2019-2026
LIQ_MIN = 0.10                              # a year's dollar volume / estimated size (data check)
MAX_RISE = 10.0                             # price change from the float date to the year-end (data check)
FUND_SIC = {6221, 6189, 6722, 6726}
FUND_NAME = re.compile(r"\b(ETF|SPDR|iShares|ProShares|Grayscale)\b|\b(Gold|Silver|Bitcoin|Ether|Oil|Commodity)\b.*"
                       r"\b(Trust|Fund)\b", re.I)
LP_NAME = re.compile(r"(,?\s+L\.\s?P\.?|,?\s+LP)\s*$", re.I)


# ---------------- data ----------------
def _frames(concept: str, unit: str, periods) -> pd.DataFrame:
    rows = []
    for per in periods:
        r = edgar._get(f"{edgar.BASE}/api/xbrl/frames/{concept}/{unit}/{per}.json")
        if r.status_code == 200:
            d = pd.DataFrame(r.json()["data"])
            d["period"] = per
            rows.append(d)
    return pd.concat(rows, ignore_index=True)


def common_ticker(tickers: list[str]) -> str | None:
    """The first common-stock ticker (skips preferreds and units; keeps class shares like BRK-B)."""
    for t in tickers:
        t = t.upper()
        if "-" not in t or re.fullmatch(r"[A-Z]+-[A-C]", t):
            return t
    return None


def excluded(name: str, sic: int | None) -> bool:
    return (sic in FUND_SIC) or bool(FUND_NAME.search(name or "")) or bool(LP_NAME.search((name or "").strip()))


def _yahoo_daily(tickers: list[str], batch: int = 100, start: str = "2009-12-01", end: str = END
                 ) -> dict[str, pd.DataFrame]:
    import yfinance as yf

    out = {"open": [], "close": [], "adj": []}
    for i in range(0, len(tickers), batch):
        chunk = tickers[i:i + batch]
        data = with_retry(lambda chunk=chunk: yf.download(chunk, start=start, end=end, interval="1d",
                                                          auto_adjust=False, actions=False, progress=False,
                                                          threads=True))
        if data is None or data.empty or "Adj Close" not in data:
            continue                                    # nothing came back for this batch
        for k, col in (("open", "Open"), ("close", "Close"), ("adj", "Adj Close")):
            f = data[col]
            if isinstance(f, pd.Series):
                f = f.to_frame(chunk[0])
            out[k].append(f.astype("float32"))
        print(f"  Yahoo: {min(i + batch, len(tickers))}/{len(tickers)} tickers")
    if not out["adj"]:
        empty = pd.DataFrame(index=pd.DatetimeIndex([]), dtype="float32")
        return {k: empty.copy() for k in out}
    return {k: pd.concat(v, axis=1).loc[:, lambda f: ~f.columns.duplicated()] for k, v in out.items()}


def _yahoo_dollar_volume(tickers: list[str], batch: int = 100, start: str = "2009-12-01", end: str = END
                         ) -> pd.DataFrame:
    """Monthly dollar volume: the sum of daily close x volume (both split-adjusted, so the product is in dollars)."""
    import yfinance as yf

    out = []
    for i in range(0, len(tickers), batch):
        chunk = tickers[i:i + batch]
        data = with_retry(lambda chunk=chunk: yf.download(chunk, start=start, end=end, interval="1d",
                                                          auto_adjust=False, actions=False, progress=False,
                                                          threads=True))
        if data is None or data.empty or "Volume" not in data:
            continue
        c, v = data["Close"], data["Volume"]
        if isinstance(c, pd.Series):
            c, v = c.to_frame(chunk[0]), v.to_frame(chunk[0])
        dv = c.astype("float64") * v.astype("float64")
        out.append(dv.groupby(dv.index.to_period("M")).sum(min_count=1))
        print(f"  Yahoo volume: {min(i + batch, len(tickers))}/{len(tickers)} tickers")
    if not out:
        return pd.DataFrame()
    f = pd.concat(out, axis=1)
    f.index = f.index.to_timestamp("M")
    return f.loc[:, ~f.columns.duplicated()]


def add_liquidity(data: dict) -> dict:
    """Monthly dollar volume for every ticker in some year's top 900 by size (the data check needs it; saved back)."""
    if "dollar_vol" in data:
        return data
    syms = sorted(set().union(*(universe(data, y, top=900, checks=False).ticker
                                for y in range(FIRST_RANK, LAST_RANK + 1))))
    print(f"Yahoo daily volume for {len(syms):,} tickers ...")
    dv = _yahoo_dollar_volume(syms)
    empty = [t for t in syms if t not in dv.columns or dv[t].isna().all()]
    if empty:
        print(f"  no volume for {len(empty)}; asking again ...")
        again = _yahoo_dollar_volume(empty, batch=20)
        dv = pd.concat([dv.drop(columns=[t for t in again.columns if t in dv.columns]), again], axis=1)
    data["dollar_vol"] = dv
    CACHE.write_bytes(pickle.dumps(data))
    return data


def monthly(daily: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Month-end close and adjusted close, and each month's first open (indexed by month-end)."""
    month = daily["close"].index.to_period("M")
    me = {k: daily[k].groupby(month).last() for k in ("close", "adj")}
    first_open = daily["open"].groupby(month).first()
    out = {**me, "open": first_open}
    for k in out:
        out[k].index = out[k].index.to_timestamp("M")
    return out


def download() -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    quarters = [f"CY{y}Q{q}I" for y in range(2008, 2026) for q in (1, 2, 3, 4)]
    print("SEC public floats ...")
    floats = _frames("dei/EntityPublicFloat", "USD", quarters)
    floats = floats.assign(end=pd.to_datetime(floats["end"]))[["cik", "entityName", "end", "val"]]
    print(f"  {len(floats):,} float facts from {floats.cik.nunique():,} companies")
    print("SEC net income ...")
    ni = _frames("us-gaap/NetIncomeLoss", "USD", [f"CY{y}" for y in range(2008, 2026)])
    pl = _frames("us-gaap/ProfitLoss", "USD", [f"CY{y}" for y in range(2008, 2026)])
    income = pd.concat([ni.assign(pref=0), pl.assign(pref=1)])
    income["year"] = income.period.str[2:].astype(int)
    income = income.sort_values("pref").drop_duplicates(["cik", "year"])[["cik", "year", "val"]]
    cands = sorted(floats.loc[floats.val >= MIN_FLOAT, "cik"].unique())
    print(f"SEC filing headers for {len(cands):,} companies with a $1B+ float at some point ...")
    headers = edgar.company_headers([int(c) for c in cands])
    tick = {c: common_ticker(h["tickers"]) for c, h in headers.items()}
    keep = {c: t for c, t in tick.items() if t and not excluded(headers[c]["name"], headers[c]["sic"])}
    syms = sorted(set(keep.values()) | {"SPY", "^IRX"})
    print(f"Yahoo daily prices for {len(syms):,} tickers ...")
    daily = _yahoo_daily(syms)
    data = {"floats": floats, "income": income, "headers": headers, "tickers": keep, "monthly": monthly(daily),
            "spy_daily": {k: daily[k]["SPY"] for k in daily}, "irx": daily["close"]["^IRX"]}
    CACHE.write_bytes(pickle.dumps(data))
    print("saved", CACHE)


def extend_history(data: dict, start: str = "2008-06-01", end: str = "2009-12-01") -> dict:
    """Month-end prices from mid-2008, so floats dated in 2008-09 (fiscal years ending in the spring or summer, e.g.
    Walmart's July float) can be priced for the first ranking year (saved back)."""
    m = data["monthly"]
    if m["close"].index.min() <= pd.Timestamp(start) + pd.offsets.MonthEnd(1):
        return data
    syms = [t for t in m["close"].columns if not t.startswith("^")]
    print(f"Yahoo prices {start} to {end} for {len(syms):,} tickers ...")
    early = monthly(_yahoo_daily(syms, start=start, end=end))
    for k in m:
        m[k] = pd.concat([early[k].reindex(columns=m[k].columns), m[k]]).sort_index()
    CACHE.write_bytes(pickle.dumps(data))
    return data


def refetch_empty(data: dict) -> dict:
    """Yahoo drops tickers silently, or returns only recent days, in batch downloads: ask once more, ONE TICKER AT A
    TIME (batches of 20 recovered none; MarketAxess came back whole on its own), for any with no prices from December
    2009 to December 2025 (each ticker once; saved back). Tickers that are really gone stay empty."""
    m = data["monthly"]
    tried = set(data.get("refetch_single", []))
    empty = [t for t in m["adj"].columns if not t.startswith("^") and t not in tried
             and m["adj"][t].loc["2009-12-31":"2025-12-31"].isna().all()]
    if not empty:
        return data
    print(f"Yahoo returned no 2009-2025 prices for {len(empty)} tickers; asking again ...")
    again = monthly(_yahoo_daily(empty, batch=1, start="2008-06-01"))
    got = [t for t in again["adj"].columns
           if t in m["adj"].columns and again["adj"][t].count() > m["adj"][t].count()]
    for k in m:
        m[k] = pd.concat([m[k].drop(columns=got), again[k][got]], axis=1).sort_index()
    data["refetch_single"] = sorted(tried | set(empty))
    print(f"  more history for {len(got)} of {len(empty)}: {', '.join(got)}")
    CACHE.write_bytes(pickle.dumps(data))
    return data


def alpaca_fill(data: dict) -> dict:
    """Tickers Yahoo still has no 2016-2025 history for (e.g. Roku, MarketAxess): Alpaca's daily bars (SIP, from 2016;
    split-adjusted open/close/volume, split+dividend-adjusted close) fill the gaps only - Yahoo's numbers win where
    both exist. Each ticker is asked once (saved back). Years before 2016 stay missing for them."""
    m = data["monthly"]
    tried = set(data.get("alpaca_filled", []))
    todo = [t for t in m["adj"].columns if not t.startswith("^") and t not in tried
            and m["adj"][t].loc["2016-01-31":"2025-12-31"].isna().all()]
    if not todo:
        return data
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import option_spikes as osp

    s = osp._session()

    def bars(t: str, adjustment: str) -> pd.DataFrame:
        rows, tok = [], None
        while True:
            q = {"symbols": t, "timeframe": "1Day", "start": "2015-12-01", "end": ALPACA_END,
                 "adjustment": adjustment, "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            j = osp._get(s, f"{osp.DATA}/v2/stocks/bars", q)
            rows += (j.get("bars") or {}).get(t, [])
            tok = j.get("next_page_token")
            if not tok:
                break
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows)
        df.index = pd.to_datetime(df.t).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        return df[["o", "c", "v"]].astype(float)

    print(f"Alpaca daily bars for {len(todo)} tickers Yahoo has no history for ...")
    daily, dvol, got = {"open": {}, "close": {}, "adj": {}}, {}, []
    for t in todo:
        sp, al = bars(t, "split"), bars(t, "all")
        if sp.empty or al.empty:
            continue
        daily["open"][t], daily["close"][t], daily["adj"][t] = sp.o, sp.c, al.c.reindex(sp.index)
        dvol[t] = sp.c * sp.v
        got.append(t)
    if got:
        mo = monthly({k: pd.DataFrame(v) for k, v in daily.items()})
        for k in m:
            m[k] = m[k].combine_first(mo[k]) if k in mo else m[k]
        dv = pd.DataFrame(dvol)
        dv = dv.groupby(dv.index.to_period("M")).sum(min_count=1)
        dv.index = dv.index.to_timestamp("M")
        data["dollar_vol"] = data["dollar_vol"].combine_first(dv) if "dollar_vol" in data else dv
    data["alpaca_filled"] = sorted(tried | set(todo))
    print(f"  Alpaca history for {len(got)} of {len(todo)}: {', '.join(got)}")
    CACHE.write_bytes(pickle.dumps(data))
    return data


def add_fx(data: dict) -> dict:
    """Daily GBP/USD closes (Yahoo GBPUSD=X, dollars per pound) for the UK investor's view (saved back)."""
    if "gbpusd" in data:
        return data
    import yfinance as yf

    fx = with_retry(lambda: yf.download("GBPUSD=X", start="2010-12-01", end=END, interval="1d", auto_adjust=False,
                                        actions=False, progress=False))
    data["gbpusd"] = fx["Close"].squeeze().dropna().astype(float)
    CACHE.write_bytes(pickle.dumps(data))
    return data


def finish_year(data: dict) -> dict:
    """The downloads end at the 2026-12-30 close (they ran while the market was open on the 31st). After the final
    close, carry each ticker's December 2026 value to it with that day's own price ratio from one fresh download (so a
    dividend or split adjustment made since can't leak in), add the day's dollar volume and the GBP/USD close
    (saved back; runs once)."""
    if data.get("last_bar") == LAST_BAR:
        return data
    import yfinance as yf

    m, me = data["monthly"], pd.Timestamp("2026-12-31")
    for k in ("close", "adj"):
        m[k] = m[k].astype("float64")                   # Yahoo's float32 columns can't take the new values in place
    d0, d1 = pd.Timestamp("2026-12-30"), pd.Timestamp(LAST_BAR)
    todo = [t for t in m["close"].columns if not t.startswith("^") and np.isfinite(m["close"][t].get(me, np.nan))]
    done = set()

    def apply(t, c, a, v):
        if not all(x in c.index and x in a.index for x in (d0, d1)):
            return
        rc, ra = c[d1] / c[d0], a[d1] / a[d0]
        if not (np.isfinite(rc) and np.isfinite(ra) and rc > 0 and ra > 0):
            return
        m["close"].at[me, t] *= rc
        m["adj"].at[me, t] *= ra
        dv = data.get("dollar_vol")
        if dv is not None and t in dv.columns and d1 in v.index and np.isfinite(v[d1]):
            dv.at[me, t] = np.nansum([dv[t].get(me, np.nan), c[d1] * v[d1]])
        done.add(t)

    print(f"Final close {LAST_BAR} for {len(todo):,} tickers ...")
    for i in range(0, len(todo), 100):
        chunk = todo[i:i + 100]
        df = with_retry(lambda chunk=chunk: yf.download(chunk, start="2026-12-29", end="2027-01-01", interval="1d",
                                                         auto_adjust=False, actions=False, progress=False,
                                                         threads=True))
        if df is None or df.empty:
            continue
        c, a, v = df["Close"], df["Adj Close"], df["Volume"]
        if isinstance(c, pd.Series):
            c, a, v = c.to_frame(chunk[0]), a.to_frame(chunk[0]), v.to_frame(chunk[0])
        for t in chunk:
            if t in c.columns:
                apply(t, c[t].dropna(), a[t].dropna(), v[t].dropna())
    rest = [t for t in todo if t not in done and t in set(data.get("alpaca_filled", []))]
    if rest:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import option_spikes as osp

        sess = osp._session()
        for t in rest:
            got = {}
            for adj in ("split", "all"):
                j = osp._get(sess, f"{osp.DATA}/v2/stocks/bars", {"symbols": t, "timeframe": "1Day",
                             "start": "2026-12-29", "end": "2026-12-31T21:30:00Z", "adjustment": adj, "feed": "sip"})
                rows = (j.get("bars") or {}).get(t, [])
                if rows:
                    df = pd.DataFrame(rows)
                    df.index = pd.to_datetime(df.t).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
                    got[adj] = df
            if len(got) == 2:
                apply(t, got["split"].c.astype(float), got["all"].c.astype(float), got["split"].v.astype(float))
    fx = with_retry(lambda: yf.download("GBPUSD=X", start="2026-12-28", end="2027-01-01", interval="1d",
                                        auto_adjust=False, actions=False, progress=False))
    if fx is not None and not fx.empty and "gbpusd" in data:
        f = fx["Close"].squeeze().dropna().astype(float)
        if d1 in f.index:
            data["gbpusd"] = pd.concat([data["gbpusd"][data["gbpusd"].index < d1], f[f.index == d1]])
    missed = [t for t in todo if t not in done]
    print(f"  moved {len(done):,} to the final close; {len(missed)} without a {LAST_BAR} bar (kept at their last)")
    data["last_bar"] = LAST_BAR
    CACHE.write_bytes(pickle.dumps(data))
    return data


def gbp_path(hold: pd.Series, fx: pd.Series, start: float = 10_000.0) -> pd.Series:
    """Pounds at each year-end for a UK investor: changed into dollars at the last GBP/USD close before the first
    buy, kept in dollars, valued in pounds at each year-end's rate. A year with no return counts as 0% (cash)."""
    first = int(hold.index.min())
    fx0 = float(fx.loc[:f"{first - 1}-12-31"].iloc[-1])
    usd = (1 + hold.sort_index().fillna(0.0)).cumprod()
    out = {first - 1: start}
    for y, g in usd.items():
        out[int(y)] = start * float(g) * fx0 / float(fx.loc[:f"{int(y)}-12-31"].iloc[-1])
    return pd.Series(out)


def basket_path(data: dict, picks: dict[int, list[str]], fx: pd.Series | None = None, start: float = 10_000.0,
                reported: dict[int, float] | None = None, cost: float = COST) -> pd.Series:
    """Month-end values of a basket re-picked each January: equal weight at the first January open, held (not
    rebalanced) to the last December close, sold and re-bought. Year-ends match books() exactly: 1 + the picks'
    average return - 2 x costs (the buy's cost shows during the year). A pick that stops trading keeps its last
    price. `reported` = hold years known only from a filing (Cabot 2012): flat, then that return in December. With
    fx, valued in pounds (changed into dollars once, before the first buy). cost=0 for a benchmark that is simply held
    (SPY, the universe's average), as in books()."""
    m = data["monthly"]
    first = min(picks)
    out, value = {pd.Timestamp(f"{first - 1}-12-31"): start}, start
    for hy in sorted(picks):
        y, months = hy - 1, pd.date_range(f"{hy}-01-31", f"{hy}-12-31", freq="ME")
        paths = []
        for t in picks[hy]:
            if t not in m["adj"].columns:
                continue
            o, c0, a0 = (m["open"][t].get(pd.Timestamp(f"{hy}-01-31"), np.nan), m["close"][t].get(year_end(y), np.nan),
                         m["adj"][t].get(year_end(y), np.nan))
            p = m["adj"][t].reindex(months).ffill()
            if not all(np.isfinite(x) and x > 0 for x in (o, c0, a0)) or p.isna().all():
                continue
            paths.append((p / a0 * c0 / o).fillna(1.0))
        if paths:
            g = pd.concat(paths, axis=1).mean(axis=1)
        else:
            g = pd.Series(1.0, index=months)
            if reported and hy in reported:
                g.iloc[-1] = 1 + reported[hy]
        g = g * (1 - cost)
        g.iloc[-1] = g.iloc[-1] / (1 - cost) - 2 * cost
        for dt, x in g.items():
            out[dt] = value * float(x)
        value *= float(g.iloc[-1])
    path = pd.Series(out)
    if fx is not None:
        fx0 = float(fx.loc[:f"{first - 1}-12-31"].iloc[-1])
        rate = pd.Series({dt: float(fx.loc[:dt].iloc[-1]) for dt in path.index})
        path = path * fx0 / rate
    return path


def worst_fall(path: pd.Series) -> float:
    """The deepest fall from a previous high, on year-end values."""
    return float((path / path.cummax() - 1).min())


def add_press_prices(data: dict, symbols: list[str]) -> dict:
    """Prices for press-list tickers that aren't in the cache yet (saved back)."""
    have = set(data["monthly"]["adj"].columns)
    todo = sorted(set(symbols) - have)
    if todo:
        extra = monthly(_yahoo_daily(todo, start="2008-06-01"))
        for k in data["monthly"]:
            data["monthly"][k] = pd.concat([data["monthly"][k], extra[k]], axis=1)
        CACHE.write_bytes(pickle.dumps(data))
    return data


# ---------------- universe and returns (each choice uses data up to that year's last close) ----------------
def year_end(y: int) -> pd.Timestamp:
    return pd.Timestamp(f"{y}-12-31")


def latest_float(floats: pd.DataFrame, y: int) -> pd.DataFrame:
    """Per company: the latest public float dated from July 1 of y-2 to June 30 of y."""
    lo, hi = pd.Timestamp(f"{y - 2}-07-01"), pd.Timestamp(f"{y}-06-30")
    f = floats[(floats.end >= lo) & (floats.end <= hi) & (floats.val > 0)]
    return f.sort_values("end").groupby("cik").tail(1).set_index("cik")


def universe(data: dict, y: int, top: int = TOP, profitable_only: bool = False, checks: bool = True) -> pd.DataFrame:
    """The year-end stand-in for the S&P 500: size, the year's total return and last year's profit per company.
    With checks, a size whose year's trading is below LIQ_MIN of it is divided by 1,000 (at most twice: an SEC float
    tagged in the wrong unit) and companies whose price rose more than MAX_RISE since the float date are left out; an
    unknown dollar volume is kept. Floats tagged 1,000x too SMALL (e.g. GE 2011) aren't corrected: genuinely heavy
    trading (Carvana 2022) looks the same, and none of them would have made a year's top 10."""
    close, adj = data["monthly"]["close"], data["monthly"]["adj"]
    dv = data.get("dollar_vol")
    ye, prev = year_end(y), year_end(y - 1)
    if ye not in close.index or prev not in close.index:
        raise ValueError(f"no prices for {y}")
    profit = data["income"][data["income"].year == y - 1].set_index("cik")["val"]
    rows = []
    for cik, r in latest_float(data["floats"], y).iterrows():
        t = data["tickers"].get(int(cik))
        if t is None or t not in close.columns:
            continue
        p_end, a0, a1 = close.at[ye, t], adj.at[prev, t], adj.at[ye, t]
        p_float = close[t].get(r.end.to_period("M").to_timestamp("M"), np.nan)
        if not all(np.isfinite(x) and x > 0 for x in (p_end, a0, a1, p_float)):
            continue
        size = float(r.val * p_end / p_float)
        traded = dv[t].loc[f"{y}-01-01":f"{y}-12-31"].sum(min_count=1) if dv is not None and t in dv.columns \
            else np.nan
        rows.append({"cik": int(cik), "ticker": t, "name": data["headers"][int(cik)]["name"], "size": size,
                     "ret": float(a1 / a0 - 1), "profit": float(profit.get(cik, np.nan)),
                     "rise": float(p_end / p_float), "turnover": float(traded / size)})
    df = pd.DataFrame(rows)
    df["rescaled"] = 0
    if checks:
        for _ in range(2):                              # floats tagged 1,000x or 1,000,000x too big
            bad = df.turnover < LIQ_MIN
            df.loc[bad, "size"] /= 1000
            df.loc[bad, "turnover"] *= 1000
            df.loc[bad, "rescaled"] += 1
        df = df[(df.rise <= MAX_RISE) & ~(df.turnover < LIQ_MIN)]
    df = df.sort_values("size", ascending=False).drop_duplicates("ticker")
    if profitable_only:
        df = df[~(df.profit <= 0)]                      # unknown counts as profitable
    return df.head(top).reset_index(drop=True)


def hold_return(m: dict, t: str, y: int, months: int = 12) -> float:
    """Bought at the first open of January y+1, sold at the last close of the holding period (dividends included).
    The overnight gap from the last close of y to the first open is taken out."""
    ye, jan = year_end(y), pd.Timestamp(f"{y + 1}-01-31")
    end = pd.Timestamp(f"{y + 1}-01-01") + pd.offsets.MonthEnd(months)
    if t not in m["adj"].columns:
        return np.nan
    a = m["adj"][t]
    o, c0, a0 = m["open"][t].get(jan, np.nan), m["close"][t].get(ye, np.nan), a.get(ye, np.nan)
    held = a.loc[jan:end].dropna()                      # a stock that stops trading: its last price
    if held.empty or not all(np.isfinite(x) and x > 0 for x in (o, c0, a0)):
        return np.nan
    return float(held.iloc[-1] / a0 * c0 / o - 1)


def tbill(irx: pd.Series, y: int) -> float:
    """The year's average 13-week T-bill yield (a year's interest on cash)."""
    x = irx[str(y)].dropna()
    return float(x.mean() / 100) if len(x) else np.nan


def books(data: dict, years=range(FIRST_RANK, LAST_RANK + 1), months: int = 12, profitable_only: bool = False,
          universes: dict | None = None) -> pd.DataFrame:
    """One row per hold year: the #1, top 5 and top 10 (equal weight) after costs, the equal-weight universe and SPY."""
    m = data["monthly"]
    rows = []
    for y in years:
        u = universes[y] if universes is not None else universe(data, y, profitable_only=profitable_only)
        ranked = u.sort_values("ret", ascending=False)
        r = {t: hold_return(m, t, y, months) for t in u.ticker}
        row = {"year": y + 1, "pick": ranked.ticker.iloc[0], "pick_name": ranked.name.iloc[0],
               "pick_prev": ranked.ret.iloc[0], "n": len(u), "spy": hold_return(m, "SPY", y, months),
               "ew": float(np.nanmean(list(r.values()))), "rf": tbill(data["irx"], y + 1) * months / 12}
        for k in (1, 5, 10, 50):
            got = [r[t] for t in ranked.ticker.head(k)]
            row[f"top{k}"] = float(np.nanmean(got)) - 2 * COST
            row[f"top{k}_hi"] = float(np.nanmean(got)) - 2 * COST_HI
        vals = np.array([v for v in r.values() if np.isfinite(v)])
        p = r.get(row["pick"], np.nan)
        # share of the OTHER stocks it beat (1.0 = the best, 0.5 = a random stock's average)
        row["pick_pct"] = float((vals < p).sum() / (len(vals) - 1)) if np.isfinite(p) and len(vals) > 1 else np.nan
        row["top5_names"] = ", ".join(ranked.ticker.head(5))
        rows.append(row)
    return pd.DataFrame(rows).set_index("year")


def stats(r: pd.Series, spy: pd.Series, ew: pd.Series, rf: pd.Series) -> dict:
    ok = r.notna() & spy.reindex(r.index).notna() & ew.reindex(r.index).notna()
    r, spy, ew, rf = r[ok], spy.reindex(r.index)[ok], ew.reindex(r.index)[ok], rf.reindex(r.index)[ok]
    n = len(r)
    d = r - ew
    out = {"n": n, "mean": r.mean(), "median": r.median(), "cagr": float(np.prod(1 + r) ** (1 / n) - 1),
           "worst": r.min(), "best": r.max(), "sharpe": float((r - rf).mean() / (r - rf).std()),
           "beat_spy": int((r > spy).sum()), "beat_ew": int((r > ew).sum()),
           "ex_ew": d.mean(),
           "ex_ew_t": float(d.mean() / (d.std() / np.sqrt(n))) if n > 2 and d.std() > 1e-12 else np.nan,
           "ex_ew_med": d.median(), "ex_spy": (r - spy).mean()}
    for i, part in enumerate((r.index < HALF, r.index >= HALF), 1):
        out[f"ex_ew_h{i}"] = d[part].mean()
        out[f"cagr_h{i}"] = float(np.prod(1 + r[part]) ** (1 / part.sum()) - 1)
    return out


def passes(st: dict, spy_cagr: float) -> bool:
    return bool(st["ex_ew"] > 0 and st["ex_ew_t"] >= 2 and st["ex_ew_h1"] > 0 and st["ex_ew_h2"] > 0
                and st["cagr"] > spy_cagr)


def missing_count(data: dict, y: int, top: int = TOP) -> int:
    """How many of the year's 500 largest US filers by public float have no prices here (bought out, bankrupt, or no
    Yahoo history) - what survivors-only data leaves out."""
    f = latest_float(data["floats"], y)
    f = f[[not excluded(data["headers"].get(int(c), {}).get("name", n), data["headers"].get(int(c), {}).get("sic"))
           for c, n in zip(f.index, f.entityName)]].nlargest(top, "val")
    adj = data["monthly"]["adj"]
    ok = [(t := data["tickers"].get(int(c))) is not None and t in adj.columns and np.isfinite(adj[t].get(year_end(y), np.nan))
          for c in f.index]
    return int(len(ok) - sum(ok))


# ---------------- report ----------------
ALTERNATIVES = {2017: "NRG", 2020: "ETSY", 2025: "WDC"}
# Hold returns prices can't give (no Yahoo or Alpaca history), from the company's own filing; used only when the
# price-based return is missing. Year-end to year-end with dividends reinvested (the buy is at the first January open
# elsewhere, so this is a close approximation, not the same fill).
REPORTED_HOLDS = {
    (2011, "CTRA"): (249.96 / 190.32 - 1,
                     "Cabot's FY2012 10-K stock performance graph ($100 on 2007-12-31, dividends reinvested): "
                     "$190.32 at 2011-12-31, $249.96 at 2012-12-31 - https://www.sec.gov/Archives/edgar/data/"
                     "0000858470/000104746913001948/a2212957z10-k.htm"),
}   # named in the press list's notes


def calendar_return(m: dict, t: str, y: int) -> float:
    if t not in m["adj"].columns:
        return np.nan
    a = m["adj"][t]
    a0, a1 = a.get(year_end(y - 1), np.nan), a.get(year_end(y), np.nan)
    return float(a1 / a0 - 1) if np.isfinite(a0) and np.isfinite(a1) and a0 > 0 else np.nan


def press_book(data: dict, alternatives: dict | None = None) -> pd.DataFrame:
    """The press-reported best S&P 500 stock of each year, bought the next January and held 12 months."""
    m = data["monthly"]
    rows = []
    for _, p in pd.read_csv(PRESS).iterrows():
        y, t = int(p.year), str(p.ticker)
        if alternatives and y in alternatives:
            t = alternatives[y]
        h, src = hold_return(m, t, y), "prices"
        if not np.isfinite(h) and (y, t) in REPORTED_HOLDS:
            h, src = REPORTED_HOLDS[(y, t)][0], "10-K"
        rows.append({"year": y + 1, "ticker": t, "company": p.company, "reported": float(p.reported_return),
                     "yahoo_cal": calendar_return(m, t, y), "hold": h - 2 * COST, "source": src})
    return pd.DataFrame(rows).set_index("year")


def pct(x, signed: bool = True) -> str:
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x:+.1%}" if signed else f"{x:.1%}"


def tval(x) -> str:
    return "-" if x is None or not np.isfinite(x) else f"{x:+.1f}"


def stat_row(label: str, st: dict) -> str:
    return (f"| {label} | {pct(st['cagr'])} | {pct(st['mean'])} | {pct(st['median'])} | {pct(st['worst'])} | "
            f"{pct(st['best'])} | {st['sharpe']:.2f} | {st['beat_spy']}/{st['n']} | {st['beat_ew']}/{st['n']} | "
            f"{pct(st['ex_ew'])} ({tval(st['ex_ew_t'])}) | {pct(st['ex_ew_h1'])} | {pct(st['ex_ew_h2'])} |")


def main() -> None:
    data = pickle.loads(CACHE.read_bytes())
    data = refetch_empty(extend_history(data))
    press = pd.read_csv(PRESS)
    data = add_press_prices(data, list(press.ticker) + list(ALTERNATIVES.values()))
    data = finish_year(add_fx(alpaca_fill(add_liquidity(data))))
    years = range(FIRST_RANK, LAST_RANK + 1)
    uni = {y: universe(data, y) for y in years}
    chk = {y: universe(data, y, profitable_only=True) for y in years}
    b = books(data, years, universes=uni)
    bc = books(data, years, universes=chk)
    pb, pa = press_book(data), press_book(data, ALTERNATIVES)
    st = {"#1 (last year's best)": stats(b.top1, b.spy, b.ew, b.rf),
          "Top 5": stats(b.top5, b.spy, b.ew, b.rf), "Top 10": stats(b.top10, b.spy, b.ew, b.rf),
          "Top 50 (context, not pre-registered)": stats(b.top50, b.spy, b.ew, b.rf),
          "#1 at 0.20% costs": stats(b.top1_hi, b.spy, b.ew, b.rf),
          "#1, profit-rule universe": stats(bc.top1, bc.spy, bc.ew, bc.rf),
          "Top 5, profit-rule universe": stats(bc.top5, bc.spy, bc.ew, bc.rf),
          "Top 10, profit-rule universe": stats(bc.top10, bc.spy, bc.ew, bc.rf),
          "Press list (reported #1)": stats(pb.hold, b.spy, b.ew, b.rf),
          "Press list, alternatives": stats(pa.hold, b.spy, b.ew, b.rf),
          "Equal-weight universe": stats(b.ew, b.spy, b.ew, b.rf), "SPY": stats(b.spy, b.spy, b.ew, b.rf)}
    spy_cagr = st["SPY"]["cagr"]
    verdict = passes(st["#1 (last year's best)"], spy_cagr)

    L = ["# Buying last year's best-performing S&P 500 stock each January", "",
         f"_Generated by `research/sp500_winner.py`. Ranking years {FIRST_RANK}-{LAST_RANK}, held "
         f"{FIRST_RANK + 1}-{LAST_RANK + 1} (2026 to the {LAST_BAR} close). Stand-in universe: the 500 largest US "
         "10-K filers by public float at each year-end (no membership list here). Survivors-only prices (Yahoo, "
         "today's tickers). Costs 0.05% each way unless stated. Returns include dividends._", "",
         f"**Pre-registered pass rule** (#1 pick vs the equal-weight universe: mean > 0 with t >= 2, > 0 in both "
         f"halves, compound return above SPY's): **{'PASS' if verdict else 'FAIL'}**.", "",
         "## Summary (hold year by hold year, 16 years)", "",
         "| Book | Compound/yr | Mean | Median | Worst year | Best year | Sharpe | Beat SPY | Beat equal-weight | "
         "Excess vs equal-weight (t) | 2011-18 | 2019-26 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [stat_row(k, v) for k, v in st.items()]
    s1 = st["#1 (last year's best)"]
    L += ["", f"Sharpe from 16 yearly returns has a 95% range of roughly +-0.5. The #1 pick lost money in "
          f"{int((b.top1 < 0).sum())} of 16 years; it ranked on average at the {b.pick_pct.mean():.0%} mark of its "
          f"universe the next year (50% = middle; median {b.pick_pct.median():.0%}).", "",
          "## Year by year (stand-in universe)", "",
          "| Ranked on | #1 pick | Its return that year | Held | Held return | Equal-weight | SPY | Rank next year "
          "(100% = best) | Top 5 that year | Press #1 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for hy, r in b.iterrows():
        pr = press[press.year == hy - 1]
        L.append(f"| {hy - 1} | {r.pick} ({r.pick_name}) | {pct(r.pick_prev)} | {hy} | {pct(r.top1)} | {pct(r.ew)} | "
                 f"{pct(r.spy)} | {pct(r.pick_pct, False)} | {r.top5_names} | "
                 f"{pr.ticker.iloc[0] if len(pr) else '-'} |")
    agree = sum(r.pick == (press[press.year == hy - 1].ticker.iloc[0] if (press.year == hy - 1).any() else None)
                for hy, r in b.iterrows())
    L += ["", f"The stand-in's #1 matches the press-reported #1 in {agree} of {len(b)} years.", "",
          "## Press list: the reported best S&P 500 stock, bought the next January", "",
          "| Year | Reported best | Reported gain | Yahoo calendar-year return | Held | Held return | Equal-weight | SPY | "
          "Rank next year (100% = best) |", "|---|---|---|---|---|---|---|---|---|"]
    m = data["monthly"]
    press_rank = {}
    for hy, r in pb.iterrows():
        vals = np.array([hold_return(m, t, hy - 1) for t in uni[hy - 1].ticker])
        vals = vals[np.isfinite(vals)]
        x = r.hold + 2 * COST
        press_rank[hy] = float((vals < x).mean()) if np.isfinite(x) and len(vals) else np.nan
        L.append(f"| {hy - 1} | {r.ticker} ({r.company}) | {pct(r.reported)} | {pct(r.yahoo_cal)} | {hy} | "
                 f"{pct(r.hold)}{' (10-K)' if r.source == '10-K' else ''} | {pct(b.ew.get(hy))} | "
                 f"{pct(b.spy.get(hy))} | {pct(press_rank[hy], False)} |")
    pr_ = pd.Series(press_rank).dropna()
    L += ["", f"The reported winner ranked on average at the {pr_.mean():.0%} mark of the 500 the next year (median "
          f"{pr_.median():.0%}); it beat the median stock in {int((pr_ > 0.5).sum())} of {len(pr_)} years."]
    for (y, t), (v, src) in REPORTED_HOLDS.items():
        if (pb.source == "10-K").any():
            L += ["", f"(10-K) {t} has no prices here; its {y + 1} return ({pct(v)} before costs) is from {src}."]
    alt = ", ".join(f"{t} for {y}" for y, t in ALTERNATIVES.items())
    L += ["", f"Alternatives named in the notes ({alt}): held return per year "
          + ", ".join(f"{hy}: {pct(v)}" for hy, v in pa.hold.items() if hy - 1 in ALTERNATIVES) + ".", "",
          "## Shorter holds (bought at January's first open; stand-in universe)", "",
          "| Hold | #1: mean vs equal-weight (t) | #1 beat equal-weight | Top 10: mean vs equal-weight (t) | "
          "Top 10 beat equal-weight |", "|---|---|---|---|---|"]
    for months in (1, 3, 6, 12):
        bm = b if months == 12 else books(data, years, months=months, universes=uni)
        row = f"| {months} month{'s' if months > 1 else ''} |"
        for col in ("top1", "top10"):
            d = bm[col] - bm.ew
            t = d.mean() / (d.std() / np.sqrt(len(d)))
            row += f" {pct(d.mean())} ({tval(t)}) | {int((d > 0).sum())}/{len(d)} |"
        L.append(row)
    fx = data["gbpusd"]
    paths = {"Press list (reported #1)": gbp_path(pb.hold, fx), "Press list, alternatives": gbp_path(pa.hold, fx),
             "#1 of the stand-in (pre-registered)": gbp_path(b.top1, fx), "Top 10 of the stand-in": gbp_path(b.top10, fx),
             "Equal-weight universe": gbp_path(b.ew, fx), "SPY": gbp_path(b.spy, fx)}
    fx0, fx1 = float(fx.loc[:f"{FIRST_RANK}-12-31"].iloc[-1]), float(fx.iloc[-1])
    L += ["", "## GBP 10,000 for a UK investor (changed into dollars once, before the first buy)", "",
          f"GBP/USD {fx0:.4f} at {fx.loc[:f'{FIRST_RANK}-12-31'].index[-1].date()} and {fx1:.4f} at "
          f"{fx.index[-1].date()}: the dollar gained {fx0 / fx1 - 1:.0%} on the pound, which adds that much to every "
          "line. No currency-exchange fees or taxes; 0.05% trading costs each way as above.", "",
          "| Version | End of 2011 | End of 2018 | End of 2026 | Worst fall (year-ends) |", "|---|---|---|---|---|"]
    for k, pth in paths.items():
        L.append(f"| {k} | GBP {pth[2011]:,.0f} | GBP {pth[2018]:,.0f} | GBP {pth[2026]:,.0f} | "
                 f"{pct(worst_fall(pth))} |")
    L += ["", "Year by year (GBP, year-end values):", "", "| End of | " + " | ".join(paths) + " |",
          "|---|" + "---|" * len(paths)]
    for y in sorted(paths["SPY"].index):
        L.append(f"| {y} | " + " | ".join(f"{pth[y]:,.0f}" for pth in paths.values()) + " |")
    def picks_of(unis: dict, k: int) -> dict:
        return {y + 1: list(unis[y].sort_values("ret", ascending=False).ticker.head(k)) for y in years}

    def per_year(r: pd.Series, lo: int, hi: int) -> float:
        x = r[(r.index >= lo) & (r.index <= hi)].dropna()
        return float(np.prod(1 + x) ** (1 / len(x)) - 1) if len(x) else np.nan

    reported = {y + 1: v for (y, t), (v, _) in REPORTED_HOLDS.items()}
    cmp_rows = []
    for label, unis, bk in (("500 largest", uni, b), ("profitable only", chk, bc)):
        for k in (1, 5, 10):
            cmp_rows.append((f"Top {k} ({label})", bk[f"top{k}"], basket_path(data, picks_of(unis, k), fx)))
    cmp_rows += [("Real winners (press #1)", pb.hold,
                  basket_path(data, {hy: [r.ticker] for hy, r in pb.iterrows()}, fx, reported=reported)),
                 ("Average of the 500", b.ew, basket_path(data, picks_of(uni, TOP), fx, cost=0.0)),
                 ("SPY", b.spy, basket_path(data, {y + 1: ["SPY"] for y in years}, fx, cost=0.0))]
    L += ["", "## Top 1 vs top 5 vs top 10", "",
          "Each January, last year's 1, 5 or 10 best performers, equal weight, held all year. 'Worst fall' is the "
          "deepest drop from a previous high at any month-end, in pounds (GBP 10,000 changed into dollars once).", "",
          "| Basket | GBP 10,000 at end-2026 | Compound a year | 2011-18 a year | 2019-26 a year | Worst year | "
          "Years lost money | Beat SPY | Worst fall (month-ends) | Sharpe |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name, r, pth in cmp_rows:
        beat = "-" if name == "SPY" else f"{int((r > b.spy).sum())}/{int(r.notna().sum())}"
        L.append(f"| {name} | GBP {pth.iloc[-1]:,.0f} | {pct(per_year(r, 2011, 2026))} | {pct(per_year(r, 2011, 2018))} "
                 f"| {pct(per_year(r, 2019, 2026))} | {pct(r.min())} | {int((r < 0).sum())} | {beat} | "
                 f"{pct(worst_fall(pth))} | {stats(r, b.spy, b.ew, b.rf)['sharpe']:.2f} |")
    L += ["", "Sharpe (from yearly returns above the T-bill rate) has a 95% range of roughly +-0.5 with 16 years. "
          "Only the #1 was fixed in advance; top 5 and top 10 were in the same run but are comparisons, not the test."]
    L += ["", "Year by year (return while held, after costs):", "",
          "| Held | Top 1 | Top 5 | Top 10 | Top 1 (profitable) | Top 5 (profitable) | Top 10 (profitable) | SPY |",
          "|---|---|---|---|---|---|---|---|"]
    for hy in b.index:
        L.append(f"| {hy} | {pct(b.top1[hy])} | {pct(b.top5[hy])} | {pct(b.top10[hy])} | {pct(bc.top1[hy])} | "
                 f"{pct(bc.top5[hy])} | {pct(bc.top10[hy])} | {pct(b.spy[hy])} |")
    agree_p = sum(bc.pick[hy] == pb.ticker[hy] for hy in bc.index if hy in pb.index)
    L += ["", f"The profitable-only #1 matches the press-reported #1 in {agree_p} of {len(bc)} years (the 500-largest "
          f"#1: {agree})."]
    nxt = universe(data, LAST_RANK + 1).sort_values("ret", ascending=False).head(10)
    L += ["", f"## The picks for January {LAST_RANK + 2} ({LAST_RANK + 1} to the {data.get('last_bar', '?')} close)",
          "", f"Stand-in universe ranked on {LAST_RANK + 1} (S&P 500 membership isn't known here; check it):", "",
          "| Rank | Stock | Return so far | Made a profit last reported year |", "|---|---|---|---|"]
    for i, (_, r) in enumerate(nxt.iterrows(), 1):
        prof = "unknown" if not np.isfinite(r.profit) else ("yes" if r.profit > 0 else "no")
        L.append(f"| {i} | {r.ticker} ({r['name']}) | {pct(r.ret)} | {prof} |")
    nxt_p = universe(data, LAST_RANK + 1, profitable_only=True).sort_values("ret", ascending=False).head(10)
    L += ["", "Profitable companies only (unknown counts as profitable): "
          + ", ".join(f"{i}. {r.ticker} {pct(r.ret)}" for i, (_, r) in enumerate(nxt_p.iterrows(), 1)) + "."]
    full = universe(data, LAST_RANK + 1).sort_values("ret", ascending=False)
    full_p = universe(data, LAST_RANK + 1, profitable_only=True).sort_values("ret", ascending=False)
    members = full[~full.ticker.isin(NOT_IN_SP500_2026)]
    members_p = full_p[~full_p.ticker.isin(NOT_IN_SP500_2026)]
    L += ["", "S&P 500 check (2026-12-31, S&P Dow Jones Indices announcements; only the names near the top): "
          + "; ".join(f"{t} {why}" for t, why in NOT_IN_SP500_2026.items()) + "; joined during 2026: "
          + ", ".join(f"{t} {d}" for t, d in JOINED_SP500_2026.items()) + ".",
          f"S&P 500 members only - top 5: {', '.join(members.ticker.head(5))}; top 10: {', '.join(members.ticker.head(10))}.",
          f"Profitable members only - top 5: {', '.join(members_p.ticker.head(5))}; "
          f"top 10: {', '.join(members_p.ticker.head(10))}."]
    L += ["", "## Data checks (added after the first run)", "",
          "SEC floats tagged 1,000x or 1,000,000x too big (a year's trading under 10% of the estimated size) are divided "
          "by 1,000 until the trading fits; a 10-fold+ price rise since the float date (broken or spliced prices) is "
          "left out. Members of the final 500 that were rescaled, and what the splice check removed:", "",
          "| Year | Rescaled members | Examples | Removed by the splice check |", "|---|---|---|---|"]
    for y in years:
        raw = universe(data, y, top=TOP + 300, checks=False)
        resc = uni[y][uni[y].rescaled > 0]
        spliced = raw[(raw.rise > MAX_RISE) & (raw["size"] >= uni[y]["size"].min())]
        L.append(f"| {y} | {len(resc)} | " + ", ".join(f"{t} (x{1000 ** k:,})" for t, k in
                                                       zip(resc.ticker[:4], resc.rescaled[:4])) + " | "
                 + (", ".join(f"{r.ticker} ({r.ret:+.0%} that year)" for _, r in spliced.iterrows()) or "-") + " |")
    unknown = sum(int(uni[y].turnover.isna().sum()) for y in years)
    L += ["", f"Members with no volume data (kept unchecked): {unknown} across the 16 years.", "",
          "## Survivors-only check", "",
          "Of each year's 500 largest US 10-K filers by public float (before pricing), how many have no Yahoo price at "
          "that year-end (bought out, merged, bankrupt or re-registered under a new SEC number since):", "",
          "| Year | Missing |", "|---|---|"]
    L += [f"| {y} | {missing_count(data, y)} |" for y in years]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print("wrote", OUT)


if __name__ == "__main__" and "--download" in sys.argv:
    download()
    sys.exit(0)

if __name__ == "__main__":
    main()
