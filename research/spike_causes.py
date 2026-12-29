"""What caused the big moves behind the 10x options - and could anyone have known?  (owner's question, 2026-12-29)

Builds on research/option_spikes.py (real weekly options on SPY QQQ NVDA TSLA AAPL AMD META AMZN PLTR COIN,
2024-02 - 2026-12, bought 2/5/10% out of the money at the close of the previous weekly expiry).

PART 1 - WHAT CAUSED THEM. The stock-weeks where at least one of those options ended 10x+ ("events") are:
  * split by a fixed rule into market-wide / sector / stock-specific, from each name's sensitivity (beta) to SPY
    and to its sector (chips = SMH for NVDA and AMD, Bitcoin for COIN; daily returns 2023-2026):
      market-wide    the SPY part is at least half the move (SPY and QQQ themselves always count as market-wide)
      sector         SPY + sector parts are at least half the move
      stock-specific otherwise
  * tagged with events scheduled in advance - an earnings release (SEC 8-K item 2.02), an FOMC decision day, the
    5 Nov 2024 election - and the 8-Ks each company filed that week (an 8-K can follow the news by up to 4 days);
  * matched to the news behind them in research/spike_catalysts.csv: HAND-CURATED from web searches on 2026-12-29,
    one source per row. Search summaries can be wrong; check a row's source before quoting it.

PART 2 - COULD ANYONE HAVE KNOWN? Twelve measures known at the entry close are tested on EVERY name-week, not
just the winners (looking only at winners is hindsight). A name-week is a BIG MOVE when the stock moved more
than 2 standard deviations of what its options priced in (|z| > 2, z = log move / (near-the-money implied vol
x sqrt(time))). Rules fixed before running:
  * each measure flags the side traders say matters (e.g. LOW implied vol vs recent realised vol = "cheap
    options"), using that name's own history up to the entry week (an expanding percentile, at least 20 past
    weeks; the VIX uses its own past 5 years; scheduled events are flags);
  * it WOULD HAVE HELPED only if: (a) flagged weeks have more big moves than the rest with t >= 2, (b) more in
    BOTH halves (2024-02 - 2025-06 and 2025-07 - 2026-12), and (c) buying the 5%-out-of-the-money strangle (call +
    put) in flagged weeks made money after paying $0.02 a share per leg above the last trade, in both halves -
    for the two directional measures (call/put volume, momentum) the 5% call or put in the flagged direction.
  Twelve measures x a few looks: about one pass at t >= 2 can come from luck alone; the both-halves rule is
  there to catch that.

Run: python research/spike_causes.py -> research/output/spike_causes.md (+ SPIKE_CAUSES.md by hand).
Downloads (split-adjusted daily bars from 2023, Bitcoin, VIX/VIX3M, 8-Ks) are cached in data/backtest/spike_causes.pkl.
"""
from __future__ import annotations

import math
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import option_spikes as osp  # noqa: E402

CACHE = ROOT / "data" / "backtest" / "spike_causes.pkl"
OUT = ROOT / "research" / "output" / "spike_causes.md"
CATALYSTS = ROOT / "research" / "spike_catalysts.csv"
HIST_START = "2023-01-01"
SECTOR = {"NVDA": "SMH", "AMD": "SMH", "COIN": "BTC"}
HALF = pd.Timestamp("2025-07-01")
SPREAD = osp.SPREAD
# FOMC decision days (the second day of each meeting), from the Federal Reserve's published calendars
FOMC = pd.to_datetime([
    "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09"])
ELECTIONS = pd.to_datetime(["2024-11-05", "2026-11-03"])
ITEMS = {"1.01": "material agreement", "1.02": "agreement ended", "2.01": "acquisition done", "2.02": "results",
         "2.03": "new debt", "2.05": "restructuring", "3.02": "share sale", "5.02": "officer/director change",
         "5.03": "bylaws", "5.07": "shareholder vote", "7.01": "Reg FD release", "8.01": "other event"}


# ---------------- data ----------------
def _bars(s, symbols, adjustment="split", cols=("o", "h", "l", "c", "v")) -> dict[str, pd.DataFrame]:
    out = {}
    for u in symbols:
        rows, tok = [], None
        while True:
            p = {"symbols": u, "timeframe": "1Day", "start": HIST_START, "end": osp.END, "adjustment": adjustment,
                 "feed": "sip", "limit": 10000}
            if tok:
                p["page_token"] = tok
            j = osp._get(s, f"{osp.DATA}/v2/stocks/bars", p)
            rows += (j.get("bars") or {}).get(u, [])
            tok = j.get("next_page_token")
            if not tok:
                break
        df = pd.DataFrame(rows)
        df.index = pd.to_datetime(df.t).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        out[u] = df[list(cols)].astype(float)
    return out


def _btc(s) -> pd.Series:
    rows, tok = [], None
    while True:
        p = {"symbols": "BTC/USD", "timeframe": "1Day", "start": HIST_START, "end": osp.END, "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = osp._get(s, "https://data.alpaca.markets/v1beta3/crypto/us/bars", p)
        rows += (j.get("bars") or {}).get("BTC/USD", [])
        tok = j.get("next_page_token")
        if not tok:
            break
    df = pd.DataFrame(rows)
    return pd.Series(df.c.values, index=pd.to_datetime(df.t).dt.tz_localize(None).dt.normalize(), name="BTC")


def _yahoo(sym: str) -> pd.Series:
    import yfinance as yf
    from ai_desk.fundamentals.yahoo import with_retry
    h = with_retry(lambda: yf.Ticker(sym).history(start="2015-01-01", end=osp.END, auto_adjust=False))
    h.index = h.index.tz_localize(None).normalize()
    return h["Close"]


def download() -> dict:
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    s = osp._session()
    data = {"adj": _bars(s, osp.UNDER + ["SMH"]), "btc": _btc(s), "vix": _yahoo("^VIX"), "vix3m": _yahoo("^VIX3M"),
            "filings": {u: osp.filings_8k(cik) for u, cik in osp.CIKS.items()}}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(pickle.dumps(data))
    return data


# ---------------- name-week table ----------------
def name_weeks(r: pd.DataFrame) -> pd.DataFrame:
    """One row per name and week from the contract table of option_spikes.measure()."""
    def leg(g, side, m, col):
        x = g[(g.side == side) & (g.otm == m)]
        return float(x[col].iloc[0]) if len(x) else np.nan
    rows = []
    for (u, entry, expiry), g in r.groupby(["under", "entry", "expiry"]):
        row = {"under": u, "entry": entry, "expiry": expiry, "spot": float(g.spot.iloc[0]),
               "move": float(g.move.iloc[0]), "earnings": bool(g.earnings.any()),
               "best_mult": float(g.mult.max()), "opt_volume": float(g.volume.sum()),
               "call_volume": float(g[g.side == "call"].volume.sum()), "put_volume": float(g[g.side == "put"].volume.sum())}
        for side in ("call", "put"):
            for m in osp.OTM:
                k = f"{side}{int(m * 100)}"
                row[f"iv_{k}"] = leg(g, side, m, "iv")
                row[f"px_{k}"] = leg(g, side, m, "price")
                row[f"val_{k}"] = leg(g, side, m, "value")
        rows.append(row)
    w = pd.DataFrame(rows)
    w["iv"] = w[["iv_call2", "iv_put2"]].mean(axis=1)
    t = (w.expiry - w.entry).dt.days.clip(lower=1) / 365
    w["implied_move"] = w.iv * np.sqrt(t)
    w["z"] = np.log1p(w.move) / w.implied_move
    w["big"] = w.z.abs() > 2
    w["strangle5"] = (w.val_call5 + w.val_put5) / (w.px_call5 + w.px_put5 + 2 * SPREAD) - 1
    w["call5"] = w.val_call5 / (w.px_call5 + SPREAD) - 1
    w["put5"] = w.val_put5 / (w.px_put5 + SPREAD) - 1
    return w.sort_values(["under", "entry"]).reset_index(drop=True)


def _rv(c: pd.Series, n: int) -> pd.Series:
    return np.log(c).diff().rolling(n).std() * math.sqrt(252)


def expanding_pct(x: pd.Series, min_n: int = 20) -> pd.Series:
    """Percentile of each value among that series' PAST values only (no lookahead)."""
    vals = x.to_numpy(dtype=float)
    out = np.full(len(vals), np.nan)
    for i in range(len(vals)):
        past = vals[:i][~np.isnan(vals[:i])]
        if len(past) >= min_n and not np.isnan(vals[i]):
            out[i] = (past < vals[i]).mean()
    return pd.Series(out, index=x.index)


def features(w: pd.DataFrame, data: dict) -> pd.DataFrame:
    """Measures known at each entry close; percentiles use only earlier weeks of the same name."""
    w = w.copy()
    vix, vix3m = data["vix"], data["vix3m"]
    for u, g in w.groupby("under"):
        px = data["adj"][u]
        c, v = px.c, px.v
        rv20, rv120 = _rv(c, 20), _rv(c, 120)
        at = lambda s: s.reindex(g.entry, method="ffill").to_numpy()  # value at the entry close (inclusive)
        w.loc[g.index, "rv20"] = at(rv20)
        w.loc[g.index, "squeeze"] = at(rv20 / rv120)
        w.loc[g.index, "mom20"] = at(c / c.shift(20) - 1)
        w.loc[g.index, "stock_vol_surge"] = at(v.rolling(5).mean() / v.rolling(60).mean())
        ov = g.opt_volume
        w.loc[g.index, "opt_vol_surge"] = (ov / ov.shift(1).rolling(8, min_periods=4).median()).to_numpy()
    w["iv_rv"] = w.iv / w.rv20
    w["skew"] = (w.iv_put5 - w.iv_call5) / w.iv
    w["call_share"] = w.call_volume / (w.call_volume + w.put_volume)
    w["vix"] = vix.reindex(w.entry, method="ffill").to_numpy()
    w["vix_term"] = (vix / vix3m).reindex(w.entry, method="ffill").to_numpy()
    vix_pct = vix.rolling(1260, min_periods=250).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
    w["vix_pct"] = vix_pct.reindex(w.entry, method="ffill").to_numpy()
    w["fomc"] = [any((d > a) & (d <= b) for d in FOMC) for a, b in zip(w.entry, w.expiry)]
    w["election"] = [any((d > a) & (d <= b) for d in ELECTIONS) for a, b in zip(w.entry, w.expiry)]
    for col in ("iv", "iv_rv", "squeeze", "skew", "opt_vol_surge", "stock_vol_surge", "call_share"):
        w[f"{col}_pct"] = w.groupby("under")[col].transform(expanding_pct)
    w["mom_pct"] = w.groupby("under")["mom20"].transform(lambda s: expanding_pct(s.abs()))
    return w


# ---------------- part 1: classification ----------------
def betas(data: dict) -> dict:
    """Daily sensitivity of each name to SPY and to its sector's own (SPY-removed) move, 2023-2026."""
    spy = np.log(data["adj"]["SPY"].c).diff()
    out = {}
    for u in osp.UNDER:
        y = np.log(data["adj"][u].c).diff()
        if u in ("SPY", "QQQ"):
            out[u] = (1.0, 0.0, 0.0)
            continue
        X = pd.DataFrame({"spy": spy})
        if u in SECTOR:
            sec = data["btc"] if SECTOR[u] == "BTC" else data["adj"]["SMH"].c
            sr = np.log(sec.reindex(spy.index, method="ffill")).diff()
            b = sr.cov(spy) / spy.var()
            X["sector"] = sr - b * spy
            out_b = b
        else:
            out_b = 0.0
        df = pd.concat([y.rename("y"), X], axis=1).dropna()
        coef = np.linalg.lstsq(np.c_[np.ones(len(df)), df.drop(columns="y").to_numpy()], df.y.to_numpy(), rcond=None)[0]
        out[u] = (float(coef[1]), float(coef[2]) if len(coef) > 2 else 0.0, float(out_b))
    return out


def kind(under: str, move: float, market_part: float, sector_part: float) -> str:
    """The fixed rule: market-wide if the SPY part is at least half the (log) move, sector if SPY + sector parts are."""
    if under in ("SPY", "QQQ") or market_part / move >= 0.5:
        return "market-wide"
    if (market_part + sector_part) / move >= 0.5:
        return "crypto" if SECTOR.get(under) == "BTC" else "sector (chips)"
    return "stock-specific"


def classify(events: pd.DataFrame, data: dict) -> pd.DataFrame:
    b = betas(data)
    ev = events.copy()
    spy = data["adj"]["SPY"].c
    rows = []
    for _, e in ev.iterrows():
        m = math.log(1 + e.move)
        M = math.log(spy[e.expiry] / spy[e.entry])
        b_mkt, b_sec, b_sec_spy = b[e.under]
        mkt = b_mkt * M
        sec = 0.0
        if e.under in SECTOR:
            s = data["btc"] if SECTOR[e.under] == "BTC" else data["adj"]["SMH"].c
            s = s.reindex(spy.index, method="ffill")
            S = math.log(s[e.expiry] / s[e.entry])
            sec = b_sec * (S - b_sec_spy * M)
        rows.append({"spy_move": math.expm1(M), "market_part": mkt / m, "sector_part": sec / m,
                     "category": kind(e.under, m, mkt, sec)})
    return pd.concat([ev.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def week_filings(events: pd.DataFrame, data: dict) -> list[str]:
    out = []
    for _, e in events.iterrows():
        f = data["filings"].get(e.under)
        if f is None:
            out.append("")
            continue
        hi = e.expiry + pd.offsets.BDay(4)
        x = f[(f.accepted > e.entry + pd.Timedelta(hours=16)) & (f.filed <= hi)]
        items = sorted({i.strip() for s in x["items"] for i in s.split(",") if i.strip() and i.strip() != "9.01"})
        out.append(", ".join(f"{i} {ITEMS.get(i, '')}".strip() for i in items))
    return out


def scheduled_tag(e) -> str:
    tags = []
    if e.earnings:
        tags.append("earnings")
    if any((d > e.entry) & (d <= e.expiry) for d in FOMC):
        tags.append("FOMC")
    if any((d > e.entry) & (d <= e.expiry) for d in ELECTIONS):
        tags.append("election")
    return ", ".join(tags)


def main_part1():
    base = osp.download()
    data = download()
    r = osp.measure(base)
    w = name_weeks(r)
    ev = w[w.best_mult >= 10].copy()
    ev = classify(ev, data)
    ev["filings"] = week_filings(ev, data)
    ev["scheduled"] = [scheduled_tag(e) for _, e in ev.iterrows()]
    return w, ev, data


# ---------------- part 2: could anyone have known? ----------------
LO, HI = 0.2, 0.8
# name, plain description, column that must exist, flag rule, how the option test is run
MEASURES = [
    ("iv_rank_low", "options cheap vs the stock's own history (implied vol in its bottom 20%)",
     "iv_pct", lambda w: w.iv_pct <= LO, "strangle"),
    ("iv_below_recent_swings", "options cheap vs the last 20 days' actual swings (implied/realised vol, bottom 20%)",
     "iv_rv_pct", lambda w: w.iv_rv_pct <= LO, "strangle"),
    ("calm_before_storm", "last 20 days unusually calm vs the last 120 (bottom 20%) - the 'coiled spring'",
     "squeeze_pct", lambda w: w.squeeze_pct <= LO, "strangle"),
    ("puts_expensive", "puts unusually expensive vs calls (skew in its top 20%) - someone paying up for protection",
     "skew_pct", lambda w: w.skew_pct >= HI, "strangle"),
    ("unusual_option_volume", "option volume in these strikes far above its 8-week norm (top 20%)",
     "opt_vol_surge_pct", lambda w: w.opt_vol_surge_pct >= HI, "strangle"),
    ("unusual_stock_volume", "the stock's 5-day volume far above its 60-day norm (top 20%)",
     "stock_vol_surge_pct", lambda w: w.stock_vol_surge_pct >= HI, "strangle"),
    ("call_or_put_rush", "calls or puts dominate that day's volume (call share top/bottom 20%) - bet that way",
     "call_share_pct", lambda w: (w.call_share_pct >= HI) | (w.call_share_pct <= LO), "dir_flow"),
    ("strong_trend", "a big 20-day move either way (size in its top 20%) - bet it continues",
     "mom_pct", lambda w: w.mom_pct >= HI, "dir_mom"),
    ("fear_high", "VIX in the top 20% of its past 5 years", "vix_pct", lambda w: w.vix_pct >= HI, "strangle"),
    ("fear_spiking", "VIX above the 3-month VIX (near-term fear above longer-term)",
     "vix_term", lambda w: w.vix_term > 1, "strangle"),
    ("earnings_week", "an earnings release that week (dates are announced weeks ahead)",
     "earnings", lambda w: w.earnings.astype(bool), "strangle"),
    ("fed_or_election_week", "a Fed decision or US election that week", "fomc",
     lambda w: (w.fomc | w.election).astype(bool), "strangle"),
]


def cluster_t(y: np.ndarray, x: np.ndarray, groups: np.ndarray) -> tuple[float, float]:
    """OLS of y on [1, x] with standard errors clustered by group (here: the expiry week, because one market-wide
    week moves many names at once). Returns (slope, t)."""
    X = np.c_[np.ones(len(x)), x.astype(float)]
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ beta
    inv = np.linalg.inv(X.T @ X)
    meat = np.zeros((2, 2))
    for g in np.unique(groups):
        m = groups == g
        sc = X[m].T @ e[m]
        meat += np.outer(sc, sc)
    G, n = len(np.unique(groups)), len(y)
    V = G / (G - 1) * (n - 1) / (n - 2) * inv @ meat @ inv
    return float(beta[1]), float(beta[1] / math.sqrt(V[1, 1])) if V[1, 1] > 0 else float("nan")


def _up(w: pd.DataFrame, ticket) -> pd.Series:
    """Direction of a directional ticket: True = buy the call. `ticket` may be a function of the table."""
    if callable(ticket):
        return ticket(w).astype(bool)
    if ticket == "dir_flow":
        return w.call_share_pct >= HI
    return w.mom20 > 0  # dir_mom: bet the 20-day move continues


def trade_return(w: pd.DataFrame, ticket) -> pd.Series:
    """Return of the ticket each measure would buy, after the $0.02-a-share spread per leg."""
    if isinstance(ticket, str) and ticket == "strangle":
        return w.strangle5
    return pd.Series(np.where(_up(w, ticket), w.call5, w.put5), index=w.index)


def evaluate_measure(w: pd.DataFrame, col: str, rule, ticket) -> dict:
    d = w[w[col].notna()].copy()
    flag = rule(d).fillna(False).astype(bool)
    ret = trade_return(d, ticket)
    out = {"weeks": len(d), "flagged": int(flag.sum()), "share": flag.mean()}
    y = d.big.astype(float).to_numpy()
    out["big_flag"], out["big_rest"] = d.big[flag].mean(), d.big[~flag].mean()
    out["diff"], out["t"] = cluster_t(y, flag.to_numpy(), d.expiry.astype("int64").to_numpy())
    first = d.entry < HALF
    for h, m in (("h1", first), ("h2", ~first)):
        out[f"big_flag_{h}"] = d.big[flag & m].mean()
        out[f"big_rest_{h}"] = d.big[~flag & m].mean()
        r = ret[flag & m].dropna()
        out[f"ret_{h}"] = r.mean() if len(r) else np.nan
        out[f"n_{h}"] = len(r)
    r = ret[flag].dropna()
    out["ret"], out["ret_median"] = r.mean(), r.median()
    out["ret_wo_best"] = r.drop(r.idxmax()).mean() if len(r) > 1 else np.nan
    out["ret_rest"] = ret[~flag].dropna().mean()
    if not (isinstance(ticket, str) and ticket == "strangle"):  # direction check: big moves the way it pointed
        up = _up(d, ticket)
        right = np.where(up, d.z > 2, d.z < -2)
        out["right_way"] = float(pd.Series(right, index=d.index)[flag].mean())
        out["wrong_way"] = float(pd.Series(np.where(up, d.z < -2, d.z > 2), index=d.index)[flag].mean())
    out["passes"] = bool(out["t"] >= 2 and out["big_flag_h1"] > out["big_rest_h1"]
                         and out["big_flag_h2"] > out["big_rest_h2"] and out["ret_h1"] > 0 and out["ret_h2"] > 0)
    return out


def part2(w: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, desc, col, rule, ticket in MEASURES:
        rows.append({"measure": name, "what": desc, **evaluate_measure(w, col, rule, ticket)})
    return pd.DataFrame(rows)


def events_flagged(w: pd.DataFrame, ev_keys: set) -> pd.DataFrame:
    """How often each measure was 'on' before the 10x weeks, vs all weeks (hindsight view - descriptive only)."""
    is_ev = pd.Series([(u, e) in ev_keys for u, e in zip(w.under, w.expiry)], index=w.index)
    rows = []
    for name, _, col, rule, _ in MEASURES:
        d = w[w[col].notna()]
        f = rule(d).fillna(False).astype(bool)
        rows.append({"measure": name, "all_weeks": f.mean(), "big_moves": f[d.big].mean(),
                     "ten_x_weeks": f[is_ev[d.index]].mean(), "n_ev": int(is_ev[d.index].sum())})
    return pd.DataFrame(rows)


def priced_in(w: pd.DataFrame) -> pd.DataFrame:
    """Do scheduled weeks surprise more? Implied move vs actual move, big-move rate, ticket returns."""
    rows = []
    for label, m in (("earnings weeks", w.earnings.astype(bool)), ("Fed/election weeks", (w.fomc | w.election) & ~w.earnings),
                     ("other weeks", ~w.earnings.astype(bool) & ~(w.fomc | w.election))):
        g = w[m]
        rows.append({"weeks": label, "n": len(g), "implied_move": g.implied_move.median(),
                     "actual_move": g.move.abs().median(), "big": g.big.mean(), "strangle5": g.strangle5.mean(),
                     "call5": g.call5.mean(), "put5": g.put5.mean()})
    return pd.DataFrame(rows)


# ---------------- write-up tables ----------------
def _pct(x, d=0):
    return "-" if pd.isna(x) else f"{x * 100:+.{d}f}%"


def _rate(x, d=1):
    return "-" if pd.isna(x) else f"{x * 100:.{d}f}%"


def catalyst_table(ev: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    c = pd.read_csv(CATALYSTS, dtype=str)
    c["expiry"] = pd.to_datetime(c.expiry)
    long = c.assign(under=c.names.str.split()).explode("under").rename(columns={"scheduled": "known"})
    m = ev.merge(long[["expiry", "under", "news_type", "known", "cause", "source", "confidence"]],
                 on=["expiry", "under"], how="left")
    return c, m


def write(w, ev, res, flagged, pin, cat, evc) -> str:
    L = []
    a = L.append
    a("# What caused the big option winners - and could anyone have known? (generated)")
    a("")
    a(f"Real weekly options on {', '.join(osp.UNDER)}, {osp.START} to {osp.END} (Alpaca), bought 2/5/10% out of the money "
      f"at the previous weekly expiry's close. {len(w)} name-weeks; a BIG MOVE = the stock moved more than 2 standard "
      f"deviations of what its options priced in (|z| > 2). Prices: last trades, not quotes; tickets pay $"
      f"{SPREAD:.2f} a share per leg above them. Hand-picked, popular names (hindsight) - see SPIKE_CAUSES.md.")
    a("")
    a("## Part 1 - what caused them")
    a("")
    a(f"{len(ev)} stock-weeks had at least one option ending 10x+ ({ev.expiry.nunique()} different weeks). "
      "Split by a fixed rule from each name's sensitivity to SPY and its sector (chips = SMH; Bitcoin for COIN):")
    a("")
    a("| Kind | Events | Median stock move (abs) | Median z |")
    a("|---|---|---|---|")
    for k, g in ev.groupby("category"):
        a(f"| {k} | {len(g)} | {g.move.abs().median() * 100:.1f}% | {g.z.abs().median():.1f} |")
    a("")
    a("News behind them (research/spike_catalysts.csv, hand-curated from web searches on 2026-12-29; one source a row; "
      "check a source before quoting it). Counted per event (stock-week):")
    a("")
    a("| News type | Events | Known date in advance: yes / partly / no |")
    a("|---|---|---|")
    for k, g in evc.groupby("news_type"):
        v = g.known.value_counts()
        a(f"| {k} | {len(g)} | {v.get('yes', 0)} / {v.get('partly', 0)} / {v.get('no', 0)} |")
    v = evc.known.value_counts()
    a(f"| **all** | **{len(evc)}** | **{v.get('yes', 0)} / {v.get('partly', 0)} / {v.get('no', 0)}** |")
    a("")
    a("'yes' = the company's own scheduled event (results, deliveries, a product event) or a fixed-date national event "
      "(Fed decision, election, a scheduled vote); 'partly' = someone else's scheduled release (a peer's results, "
      "CPI/jobs data) or a known date whose decisive twist wasn't; 'no' = unscheduled news. "
      f"Confidence in the cause: {', '.join(f'{k} {n}' for k, n in evc.confidence.value_counts().items())}.")
    a("")
    a("Every event week, with the cause found:")
    a("")
    a("| Week to | Names (stock move, best option multiple) | Kind | News | Known date? | Cause | Source | Confidence |")
    a("|---|---|---|---|---|---|---|---|")
    for _, r in cat.iterrows():
        g = evc[(evc.expiry == r.expiry) & evc.under.isin(r.names.split())]
        names = ", ".join(f"{x.under} {x.move * 100:+.0f}% ({x.best_mult:.0f}x)" for x in g.itertuples())
        kinds = "/".join(sorted(set(g.category)))
        a(f"| {r.expiry:%Y-%m-%d} | {names} | {kinds} | {r.news_type} | {r.scheduled} | {r.cause} | {r.source} | "
          f"{r.confidence} |")
    a("")
    a("## Part 2 - could anyone have known?")
    a("")
    allbig = w.big.mean()
    a(f"Base rates: {allbig * 100:.1f}% of all name-weeks were big moves (a bell curve gives 4.6%); the 5%-out-of-the-money "
      f"strangle (call + put) averaged {w.strangle5.mean() * 100:+.0f}% a ticket after the spread "
      f"(median {w.strangle5.median() * 100:+.0f}%).")
    a("")
    a("Rules fixed before running (see the script's docstring): flagged weeks need (a) more big moves than the rest "
      "with t >= 2 (standard errors clustered by week), (b) more in BOTH halves (2024-02 - 2025-06, 2025-07 - 2026-12), "
      "(c) the ticket the measure points to (5% strangle; for the two directional ones the 5% call or put that way) "
      "making money after the spread in both halves.")
    a("")
    a("| Measure | Flags when | Weeks flagged | Big moves: flagged vs rest | t | 1st half | 2nd half | Ticket return "
      "flagged (rest) | 1st / 2nd half | Without its best ticket | Passes? |")
    a("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res.itertuples():
        a(f"| {r.measure} | {r.what} | {r.flagged} of {r.weeks} ({r.share * 100:.0f}%) | {_rate(r.big_flag)} vs "
          f"{_rate(r.big_rest)} | {r.t:.1f} | {_rate(r.big_flag_h1)} vs {_rate(r.big_rest_h1)} | {_rate(r.big_flag_h2)} vs "
          f"{_rate(r.big_rest_h2)} | {_pct(r.ret)} ({_pct(r.ret_rest)}) | {_pct(r.ret_h1)} / {_pct(r.ret_h2)} | "
          f"{_pct(r.ret_wo_best)} | {'**yes**' if r.passes else 'no'} |")
    a("")
    d = res[res.measure.isin(["call_or_put_rush", "strong_trend"])]
    for r in d.itertuples():
        a(f"- {r.measure}: big moves the way it pointed {_rate(r.right_way)} of flagged weeks, the other way "
          f"{_rate(r.wrong_way)}.")
    a("")
    a("How often each measure was 'on' before the moves (descriptive - looking only at winners is hindsight):")
    a("")
    a("| Measure | All weeks | Big-move weeks | 10x weeks |")
    a("|---|---|---|---|")
    for r in flagged.itertuples():
        a(f"| {r.measure} | {_rate(r.all_weeks, 0)} | {_rate(r.big_moves, 0)} | {_rate(r.ten_x_weeks, 0)} (of {r.n_ev}) |")
    a("")
    a("Scheduled weeks: the options already price a bigger move.")
    a("")
    a("| Weeks | n | Implied move (median) | Actual move (median, abs) | Big moves | 5% strangle | 5% call | 5% put |")
    a("|---|---|---|---|---|---|---|---|")
    for r in pin.itertuples():
        a(f"| {r.weeks} | {r.n} | {r.implied_move * 100:.1f}% | {r.actual_move * 100:.1f}% | {_rate(r.big)} | "
          f"{_pct(r.strangle5)} | {_pct(r.call5)} | {_pct(r.put5)} |")
    a("")
    return "\n".join(L)


def main():
    w, ev, data = main_part1()
    w = features(w, data)
    res = part2(w)
    keys = set(zip(ev.under, ev.expiry))
    flagged = events_flagged(w, keys)
    pin = priced_in(w)
    cat, evc = catalyst_table(ev)
    missing = evc[evc.cause.isna()]
    if len(missing):
        print("events without a catalyst row:", missing[["under", "expiry"]].to_string(index=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(write(w, ev, res, flagged, pin, cat, evc))
    pd.set_option("display.width", 250)
    print(res[["measure", "flagged", "share", "big_flag", "big_rest", "t", "big_flag_h1", "big_rest_h1", "big_flag_h2",
               "big_rest_h2", "ret", "ret_rest", "ret_h1", "ret_h2", "ret_wo_best", "passes"]].round(3).to_string(index=False))
    print(flagged.round(3).to_string(index=False))
    print(pin.round(3).to_string(index=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
