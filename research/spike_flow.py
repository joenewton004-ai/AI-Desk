"""Short selling, dark-pool volume and 'whale' option trades before the big option weeks - free data only.
(Owner's request, 2026-12-29: "test with the free data"; FINRA's sites allowed by the owner the same day.)

Follows research/spike_causes.py: the same name-weeks (SPY QQQ NVDA TSLA AAPL AMD META AMZN PLTR COIN, Feb 2024 - Dec
2026; weekly options bought 2/5/10% out of the money at the close of the previous weekly expiry). A week is a BIG
SURPRISE when the stock moved more than 2 standard deviations of what its options priced in (|z| > 2).

DATA (free; each value used only once it was public at the entry close):
  * FINRA short interest (api.finra.org, consolidatedShortInterest): shares sold short and days to cover, twice a month.
    FINRA publishes it 7 business days after the settlement date -> used from the close of the 8th trading day after.
  * FINRA daily short-sale volume (cdn.finra.org Reg SHO files CNMSshvolYYYYMMDD.txt): short sales and total volume
    reported to FINRA's off-exchange facilities. Posted by 6pm New York -> only days BEFORE the entry day are used.
  * FINRA weekly dark-pool (ATS) volume per stock (api.finra.org weeklySummary, ATS_W_SMBL) -> used once published
    (initialPublishedDate before the entry day).
  * Alpaca: raw daily stock volume (all venues), and every option trade on the entry day in the six contracts each week
    buys (the 2/5/10% calls and puts), with size, price and condition code (ISO = intermarket sweep). Alpaca keeps no
    historical option quotes, so a trade's side is guessed with the tick test (above the last different price = a buy).

MEASURES - fixed before running. Percentiles = that name's own past weeks (at least 20), as in spike_causes.
  short selling
    1 heavily_shorted            days to cover in its top 20%                                    -> 5% strangle
    2 shorts_adding_or_covering  change in short interest at the latest report: top 20% -> 5% put, bottom 20% -> 5% call
    3 short_volume_tilt          share of off-exchange volume sold short, the 5 days before entry: top 20% -> put,
                                 bottom 20% -> call
  volume
    4 off_exchange_heavy         off-exchange share of all volume, the 5 days before entry, top 20%  -> strangle
    5 dark_pool_heavy            dark-pool (ATS) share of volume in the latest published week, top 20% -> strangle
    6 market_volume_surge        SPY's 5-day volume vs its 60-day average at the entry close, top 20% -> strangle
  whale option trades (the entry day, the six contracts)
    7 whale_trades               premium in single-leg trades of $25,000+, top 20%                   -> strangle
    8 sweeps                     share of the contracts traded that came as intermarket sweeps, top 20% -> strangle
    9 whale_calls_or_puts        call share of the $25,000+ premium: top 20% -> call, bottom 20% -> put (weeks with
                                 no $25,000+ trade are not tested)
   10 whale_buying_tilt          tick test: net call buying minus net put buying in $25,000+ trades, as a share of
                                 their premium: top 20% -> call, bottom 20% -> put (same weeks as 9)
PASS RULE (as in spike_causes): flagged weeks have more big surprises with t >= 2 (standard errors clustered by week),
more in BOTH halves (2024-02 - 2025-06, 2025-07 - 2026-12), and the ticket makes money after $0.02 a share per leg in
both halves. Ten measures: about one 'pass' at t >= 2 can come from luck; the both-halves rules are there to catch it.

Run: python research/spike_flow.py --download   (FINRA + ~10M option trades; cached in data/backtest/spike_flow.pkl)
     python research/spike_flow.py              -> research/output/spike_flow.md (+ SPIKE_FLOW.md by hand)
"""
from __future__ import annotations

import pickle
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import option_spikes as osp  # noqa: E402
import spike_causes as sc  # noqa: E402

CACHE = ROOT / "data" / "backtest" / "spike_flow.pkl"
OUT = ROOT / "research" / "output" / "spike_flow.md"
FINRA_API = "https://api.finra.org/data/group/otcMarket/name/"
FINRA_DAILY = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol{:%Y%m%d}.txt"
OPT_TRADES = "https://data.alpaca.markets/v1beta1/options/trades"
SI_LAG = 8              # short interest: published on the 7th business day after settlement -> usable on the 8th
WHALE = 25_000          # a 'whale' trade: single-leg premium (price x size x 100) of $25,000 or more
ISO = set("Sbd")        # intermarket sweep codes (ISOI, single-leg auction ISO, single-leg cross ISO)
CANCEL = set("ACEG")    # cancelled / corrected reports
SINGLE = set("ISabcdeBDFHJ") | {""}   # single-leg trades (incl. late reports); multi-leg and stock-option codes excluded
LO, HI = sc.LO, sc.HI


# ---------------- downloads ----------------
def finra_api(name: str, filters: list, limit: int = 5000) -> list[dict]:
    rows, offset = [], 0
    while True:
        r = requests.post(FINRA_API + name, json={"limit": limit, "offset": offset, "compareFilters": filters},
                          headers={"Accept": "application/json"}, timeout=90)
        r.raise_for_status()
        j = r.json() if r.text.strip() else []
        rows += j
        total = int(r.headers.get("Record-Total", len(rows)))
        offset += limit
        if not j or offset >= total:
            return rows


def short_interest() -> pd.DataFrame:
    rows = []
    for u in osp.UNDER:
        rows += finra_api("consolidatedShortInterest", [{"compareType": "equal", "fieldName": "symbolCode", "fieldValue": u}])
    df = pd.DataFrame(rows)
    df = df[df.symbolCode.isin(osp.UNDER)]
    out = pd.DataFrame({"under": df.symbolCode, "settle": pd.to_datetime(df.settlementDate),
                        "short": df.currentShortPositionQuantity.astype(float),
                        "prev_short": df.previousShortPositionQuantity.astype(float),
                        "days_to_cover": df.daysToCoverQuantity.astype(float)})
    return out.drop_duplicates(["under", "settle"], keep="last").sort_values(["under", "settle"]).reset_index(drop=True)


def ats_weekly() -> pd.DataFrame:
    rows = []
    for u in osp.UNDER:
        rows += finra_api("weeklySummary", [{"compareType": "equal", "fieldName": "issueSymbolIdentifier", "fieldValue": u},
                                            {"compareType": "equal", "fieldName": "summaryTypeCode", "fieldValue": "ATS_W_SMBL"}])
    df = pd.DataFrame(rows)
    out = pd.DataFrame({"under": df.issueSymbolIdentifier, "week": pd.to_datetime(df.weekStartDate),
                        "published": pd.to_datetime(df.initialPublishedDate),
                        "ats_shares": df.totalWeeklyShareQuantity.astype(float)})
    return out.sort_values(["under", "week", "published"]).drop_duplicates(["under", "week"], keep="first").reset_index(drop=True)


def short_volume(days, workers: int = 4) -> pd.DataFrame:
    want = set(osp.UNDER)

    def one(d):
        for i in range(4):
            try:
                r = requests.get(FINRA_DAILY.format(d), timeout=90)
                break
            except requests.RequestException:
                time.sleep(2 + 3 * i)
        else:
            return d, None
        if r.status_code != 200:
            return d, None
        rows = []
        for line in r.text.splitlines()[1:]:
            p = line.split("|")
            if len(p) >= 5 and p[1] in want:
                rows.append((pd.Timestamp(d), p[1], float(p[2]), float(p[4])))
        return d, rows

    out, missing = [], []
    with ThreadPoolExecutor(workers) as ex:
        for d, rows in ex.map(one, days):
            if rows is None:
                missing.append(d)
            else:
                out += rows
    if missing:
        print(f"short volume: {len(missing)} trading days without a FINRA file, e.g. {missing[:3]}")
    return pd.DataFrame(out, columns=["date", "under", "short_vol", "finra_vol"])


def contract_groups(base: dict) -> dict:
    g = {}
    for c in base["contracts"]:
        g.setdefault((c["under"], c["entry"], c["expiry"]), []).append(c)
    return g


def aggregate(trades: list[dict]) -> dict:
    """One contract's trades on one day (time order) -> volume, sweeps, $25,000+ trades and their tick-test sign."""
    vol = iso = n = whale_n = 0
    whale_prem = whale_signed = 0.0
    last, sign = None, 0
    for x in trades:
        c = x.get("c", "") or ""
        if c in CANCEL:
            continue
        size, px = int(x["s"]), float(x["p"])
        vol += size
        n += 1
        if c in ISO:
            iso += size
        if c in SINGLE:
            if last is not None and px != last:
                sign = 1 if px > last else -1
            last = px
            prem = px * size * 100
            if prem >= WHALE:
                whale_n += 1
                whale_prem += prem
                whale_signed += sign * prem
    return {"vol": vol, "trades": n, "iso_vol": iso, "whale_n": whale_n, "whale_prem": whale_prem,
            "whale_signed": whale_signed}


_local = threading.local()


def _sess():
    if not hasattr(_local, "s"):
        _local.s = osp._session()
    return _local.s


def entry_day_trades(symbols: list[str], day: pd.Timestamp) -> dict[str, list]:
    out = {s: [] for s in symbols}
    tok = None
    while True:
        p = {"symbols": ",".join(symbols), "start": f"{day:%Y-%m-%d}T08:00:00Z", "end": f"{day:%Y-%m-%d}T23:59:59Z",
             "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = osp._get(_sess(), OPT_TRADES, p)
        for sym, tr in (j.get("trades") or {}).items():
            out.setdefault(sym, []).extend(tr)
        tok = j.get("next_page_token")
        if not tok:
            return out


def whale_download(base: dict, done: dict, save, workers: int = 4) -> dict:
    groups = contract_groups(base)
    todo = [k for k in groups if k not in done]
    print(f"whale trades: {len(done)} name-weeks cached, {len(todo)} to fetch")

    def job(k):
        cs = groups[k]
        tr = entry_day_trades([c["symbol"] for c in cs], k[1])
        return k, [{"symbol": c["symbol"], "side": c["side"], "otm": c["otm"], **aggregate(tr.get(c["symbol"], []))}
                   for c in cs]

    t0, n = time.time(), 0
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(job, k) for k in todo]
        for f in as_completed(futs):
            k, rows = f.result()
            done[k] = rows
            n += 1
            if n % 50 == 0:
                save()
                print(f"  {n}/{len(todo)} name-weeks, {(time.time() - t0) / 60:.1f} min", flush=True)
    save()
    return done


def download() -> dict:
    data = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}

    def save():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_bytes(pickle.dumps(data))

    if "raw" not in data:
        data["raw"] = sc._bars(osp._session(), osp.UNDER, adjustment="raw")
        save()
    days = [d for d in data["raw"]["SPY"].index if d >= pd.Timestamp("2023-11-01")]
    if "si" not in data:
        data["si"] = short_interest()
        save()
    if "ats" not in data:
        data["ats"] = ats_weekly()
        save()
    if "sv" not in data:
        data["sv"] = short_volume(days)
        save()
    base = osp.download()
    whale_download(base, data.setdefault("whale", {}), save)   # fills data["whale"] in place, saving as it goes
    return data


# ---------------- measures (each value as known at the entry close) ----------------
def si_available(settle: pd.Series, trading_days: pd.DatetimeIndex, lag: int = SI_LAG) -> pd.Series:
    """First close at which a short-interest report could be used: the lag-th trading day after settlement."""
    pos = trading_days.searchsorted(settle.to_numpy(), side="right") + lag - 1
    pos = np.minimum(pos, len(trading_days) - 1)
    return pd.Series(trading_days[pos], index=settle.index)


def short_interest_at(si: pd.DataFrame, entries: pd.DataFrame, trading_days) -> pd.DataFrame:
    """Latest report usable at each (under, entry): days to cover and the change vs the previous report."""
    si = si.copy()
    si["available"] = si_available(si.settle, trading_days)
    si["si_change"] = si.short / si.prev_short - 1
    out = []
    for u, g in entries.groupby("under"):
        s = si[si.under == u].sort_values("available")
        if s.empty:
            out.append(pd.DataFrame({"idx": g.index, "days_to_cover": np.nan, "si_change": np.nan}))
            continue
        m = pd.merge_asof(g[["entry"]].reset_index().sort_values("entry"), s[["available", "days_to_cover", "si_change"]],
                          left_on="entry", right_on="available", direction="backward")
        out.append(pd.DataFrame({"idx": m["index"], "days_to_cover": m.days_to_cover, "si_change": m.si_change}))
    return pd.concat(out).set_index("idx").sort_index()


def before_entry(daily: pd.Series, entry: pd.Timestamp, n: int = 5) -> pd.Series:
    """The n trading days strictly before the entry day (FINRA's daily files appear after the close)."""
    return daily[daily.index < entry].tail(n)


def flow_features(w: pd.DataFrame, data: dict) -> pd.DataFrame:
    w = w.copy()
    days = data["raw"]["SPY"].index
    w = w.join(short_interest_at(data["si"], w[["under", "entry"]], days))
    sv = data["sv"].set_index("date")
    for u, g in w.groupby("under"):
        vol = data["raw"][u].v
        s = sv[sv.under == u]
        sv_share, off, ats_share = [], [], []
        a = data["ats"][data["ats"].under == u]
        for e in g.entry:
            x = before_entry(s.short_vol, e)
            y = before_entry(s.finra_vol, e)
            sv_share.append(x.sum() / y.sum() if len(y) == 5 and y.sum() > 0 else np.nan)
            v = vol.reindex(y.index)
            off.append(y.sum() / v.sum() if len(y) == 5 and v.notna().all() and v.sum() > 0 else np.nan)
            pub = a[a.published < e]
            if len(pub):
                last = pub.iloc[-1]
                wk = vol[(vol.index >= last.week) & (vol.index < last.week + pd.Timedelta(days=7))]
                ats_share.append(last.ats_shares / wk.sum() if wk.sum() > 0 else np.nan)
            else:
                ats_share.append(np.nan)
        w.loc[g.index, "short_vol_share"] = sv_share
        w.loc[g.index, "off_exchange"] = off
        w.loc[g.index, "dark_pool"] = ats_share
    spy = data["raw"]["SPY"].v
    surge = spy.rolling(5).mean() / spy.rolling(60).mean()
    w["market_volume"] = surge.reindex(w.entry, method="ffill").to_numpy()
    # whale option trades on the entry day
    rows = []
    for (u, entry, expiry), cs in data["whale"].items():
        c = pd.DataFrame(cs)
        calls, puts = c[c.side == "call"], c[c.side == "put"]
        prem = c.whale_prem.sum()
        rows.append({"under": u, "entry": entry, "whale_prem": prem, "whale_n": int(c.whale_n.sum()),
                     "sweep_share": c.iso_vol.sum() / c.vol.sum() if c.vol.sum() > 0 else np.nan,
                     "whale_call_share": calls.whale_prem.sum() / prem if prem > 0 else np.nan,
                     "whale_tilt": (calls.whale_signed.sum() - puts.whale_signed.sum()) / prem if prem > 0 else np.nan,
                     "opt_trades": int(c.trades.sum())})
    wh = pd.DataFrame(rows)
    w = w.merge(wh, on=["under", "entry"], how="left")
    for col in ("days_to_cover", "si_change", "short_vol_share", "off_exchange", "dark_pool", "market_volume",
                "whale_prem", "sweep_share", "whale_call_share", "whale_tilt"):
        w[f"{col}_pct"] = w.groupby("under")[col].transform(sc.expanding_pct)
    return w


def _tails(col):
    return lambda w: (w[col] >= HI) | (w[col] <= LO)


MEASURES = [
    ("heavily_shorted", "days to cover (shares short / average daily volume) in its top 20%",
     "days_to_cover_pct", lambda w: w.days_to_cover_pct >= HI, "strangle"),
    ("shorts_adding_or_covering", "short interest up most since the last report -> put; down most -> call",
     "si_change_pct", _tails("si_change_pct"), lambda w: w.si_change_pct <= LO),
    ("short_volume_tilt", "most of the off-exchange volume sold short (5 days) -> put; least -> call",
     "short_vol_share_pct", _tails("short_vol_share_pct"), lambda w: w.short_vol_share_pct <= LO),
    ("off_exchange_heavy", "unusually much of the stock trading off-exchange (5 days, top 20%)",
     "off_exchange_pct", lambda w: w.off_exchange_pct >= HI, "strangle"),
    ("dark_pool_heavy", "unusually much trading in dark pools (latest published week, top 20%)",
     "dark_pool_pct", lambda w: w.dark_pool_pct >= HI, "strangle"),
    ("market_volume_surge", "the whole market (SPY) trading far more than usual (5 vs 60 days, top 20%)",
     "market_volume_pct", lambda w: w.market_volume_pct >= HI, "strangle"),
    ("whale_trades", "$25,000+ trades in these options on the entry day: premium in its top 20%",
     "whale_prem_pct", lambda w: w.whale_prem_pct >= HI, "strangle"),
    ("sweeps", "share of these options bought or sold as intermarket sweeps, top 20%",
     "sweep_share_pct", lambda w: w.sweep_share_pct >= HI, "strangle"),
    ("whale_calls_or_puts", "the $25,000+ trades mostly in calls -> call; mostly in puts -> put",
     "whale_call_share_pct", _tails("whale_call_share_pct"), lambda w: w.whale_call_share_pct >= HI),
    ("whale_buying_tilt", "whales net buying calls (tick test) -> call; net buying puts -> put",
     "whale_tilt_pct", _tails("whale_tilt_pct"), lambda w: w.whale_tilt_pct >= HI),
]


def part2(w: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([{"measure": n, "what": d, **sc.evaluate_measure(w, col, rule, ticket)}
                         for n, d, col, rule, ticket in MEASURES])


def events_view(w: pd.DataFrame, ev_keys: set) -> pd.DataFrame:
    is_ev = pd.Series([(u, e) in ev_keys for u, e in zip(w.under, w.expiry)], index=w.index)
    rows = []
    for name, _, col, rule, _ in MEASURES:
        d = w[w[col].notna()]
        f = rule(d).fillna(False).astype(bool)
        rows.append({"measure": name, "all_weeks": f.mean(), "big_moves": f[d.big].mean(),
                     "ten_x_weeks": f[is_ev[d.index]].mean(), "n_ev": int(is_ev[d.index].sum())})
    return pd.DataFrame(rows)


def _mean_t(e: np.ndarray, groups: np.ndarray) -> tuple[float, float]:
    """Mean and its t, standard errors clustered by group (one market-wide week = one piece of evidence)."""
    e, groups = np.asarray(e, float), np.asarray(groups)
    n, keys = len(e), np.unique(groups)
    if n < 3 or len(keys) < 3:
        return float("nan"), float("nan")
    m = e.mean()
    v = sum((e[groups == k] - m).sum() ** 2 for k in keys) * len(keys) / (len(keys) - 1) / n ** 2
    return float(m), float(m / np.sqrt(v)) if v > 0 else float("nan")


def direction_vs_average(w: pd.DataFrame) -> pd.DataFrame:
    """POST-HOC (added after the main table): do the directional measures pick better calls/puts than average?
    Excess = the picked 5% call or put minus the average 5% call or put of all weeks in the same half."""
    rows = []
    for name, _, col, rule, ticket in MEASURES:
        if isinstance(ticket, str):
            continue
        d = w[w[col].notna()].copy()
        f = rule(d).fillna(False).astype(bool)
        up = ticket(d).astype(bool)
        half = np.where(d.entry < sc.HALF, 1, 2)
        avg_c = d.call5.groupby(half).transform("mean")
        avg_p = d.put5.groupby(half).transform("mean")
        ex = pd.Series(np.where(up, d.call5 - avg_c, d.put5 - avg_p), index=d.index)[f].dropna()
        m, t = _mean_t(ex.to_numpy(), d.expiry[ex.index].astype("int64").to_numpy())
        rows.append({"measure": name, "calls_picked": d.call5[f & up].mean(), "all_calls": d.call5.mean(),
                     "puts_picked": d.put5[f & ~up].mean(), "all_puts": d.put5.mean(), "excess": m, "t": t})
    return pd.DataFrame(rows)


def _p(x, d=0):
    return "-" if pd.isna(x) else f"{x * 100:+.{d}f}%"


def _r(x, d=1):
    return "-" if pd.isna(x) else f"{x * 100:.{d}f}%"


def write(w, res, view, top, dva) -> str:
    L = []
    a = L.append
    a("# Short selling, dark pools and whale option trades before big option weeks (generated)")
    a("")
    a(f"Same {len(w)} name-weeks as research/output/spike_causes.md ({osp.START} to {osp.END}; {', '.join(osp.UNDER)}). "
      f"Free data: FINRA short interest, daily short volume, weekly dark-pool volume; Alpaca's raw daily volume and "
      f"every option trade on the entry day in the six contracts bought (2/5/10% calls and puts). Each value is used "
      f"only once public at the entry close. A BIG SURPRISE = |z| > 2 ({w.big.mean() * 100:.1f}% of weeks).")
    a("")
    a("## Data coverage")
    a("")
    a("| Measure input | Weeks with a value | Median | 10th - 90th percentile |")
    a("|---|---|---|---|")
    for col, label, f in (("days_to_cover", "days to cover", "{:.2f}"), ("si_change", "short interest change", "pct"),
                          ("short_vol_share", "short share of off-exchange volume", "pct"),
                          ("off_exchange", "off-exchange share of all volume", "pct"),
                          ("dark_pool", "dark-pool share of all volume", "pct"),
                          ("market_volume", "SPY 5-day / 60-day volume", "{:.2f}"),
                          ("whale_prem", "$25,000+ premium on the entry day", "usd"),
                          ("sweep_share", "sweep share of contracts traded", "pct")):
        x = w[col].dropna()
        fmt = (lambda v: f"{v * 100:.1f}%") if f == "pct" else (lambda v: f"${v:,.0f}") if f == "usd" else f.format
        a(f"| {label} | {len(x)} | {fmt(x.median())} | {fmt(x.quantile(0.1))} - {fmt(x.quantile(0.9))} |")
    nw = (w.whale_prem > 0).sum()
    a("")
    a(f"Weeks with at least one $25,000+ trade in the six contracts: {nw} of {w.whale_prem.notna().sum()}. "
      f"Entry-day option trades read: {int(w.opt_trades.sum()):,}.")
    a("")
    a("## Could these have flagged the big weeks?")
    a("")
    a("Rules fixed before running (docstring): (a) more big surprises in flagged weeks with t >= 2 (clustered by week), "
      "(b) more in both halves, (c) the ticket (5% strangle, or the 5% call/put the measure points to) makes money "
      "after $0.02 a share per leg in both halves.")
    a("")
    a("| Measure | Flags when | Weeks flagged | Big surprises: flagged vs rest | t | 1st half | 2nd half | Ticket return "
      "flagged (rest) | 1st / 2nd half | Without its best ticket | Passes? |")
    a("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res.itertuples():
        a(f"| {r.measure} | {r.what} | {r.flagged} of {r.weeks} ({r.share * 100:.0f}%) | {_r(r.big_flag)} vs "
          f"{_r(r.big_rest)} | {r.t:.1f} | {_r(r.big_flag_h1)} vs {_r(r.big_rest_h1)} | {_r(r.big_flag_h2)} vs "
          f"{_r(r.big_rest_h2)} | {_p(r.ret)} ({_p(r.ret_rest)}) | {_p(r.ret_h1)} / {_p(r.ret_h2)} | "
          f"{_p(r.ret_wo_best)} | {'**yes**' if r.passes else 'no'} |")
    a("")
    for r in res.itertuples():
        if not pd.isna(getattr(r, "right_way", np.nan)):
            a(f"- {r.measure}: big surprises the way it pointed {_r(r.right_way)} of flagged weeks, the other way "
              f"{_r(r.wrong_way)}.")
    a("")
    a("Post-hoc check (added after the table above, not part of the pass rule): did the directional measures pick "
      "better tickets than average? Excess = the picked 5% call or put minus the average 5% call or put that half; "
      "t clustered by week.")
    a("")
    a("| Measure | Calls it picked | All calls | Puts it picked | All puts | Excess per ticket | t |")
    a("|---|---|---|---|---|---|---|")
    for r in dva.itertuples():
        a(f"| {r.measure} | {_p(r.calls_picked)} | {_p(r.all_calls)} | {_p(r.puts_picked)} | {_p(r.all_puts)} | "
          f"{_p(r.excess)} | {r.t:.1f} |")
    a("")
    yr = w.assign(year=w.entry.dt.year).groupby("year")[["dark_pool", "days_to_cover", "off_exchange", "sweep_share"]].median()
    a("Medians by year (series that trend make 'top 20% of its own past' flag more than 20% of weeks):")
    a("")
    a("| Year | Dark-pool share | Days to cover | Off-exchange share | Sweep share |")
    a("|---|---|---|---|---|")
    for y, r in yr.iterrows():
        a(f"| {y} | {r.dark_pool * 100:.1f}% | {r.days_to_cover:.2f} | {r.off_exchange * 100:.1f}% | {r.sweep_share * 100:.1f}% |")
    a("")
    a("How often each measure was 'on' before the moves (descriptive - looking only at winners is hindsight):")
    a("")
    a("| Measure | All weeks | Big-surprise weeks | 10x weeks |")
    a("|---|---|---|---|")
    for r in view.itertuples():
        a(f"| {r.measure} | {_r(r.all_weeks, 0)} | {_r(r.big_moves, 0)} | {_r(r.ten_x_weeks, 0)} (of {r.n_ev}) |")
    a("")
    a("The 12 biggest winners: where each measure stood at the entry close (percentile of that name's own past weeks; "
      "'-' = not enough history):")
    a("")
    a("| Week to | Name | Best multiple | Move | Days to cover | Short interest change | Short-volume share | "
      "Off-exchange | Dark pool | Whale premium | Sweeps | Whale call share | Whale buying tilt |")
    a("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in top.itertuples():
        cells = [f"{getattr(r, c) * 100:.0f}" if not pd.isna(getattr(r, c)) else "-" for c in
                 ("days_to_cover_pct", "si_change_pct", "short_vol_share_pct", "off_exchange_pct", "dark_pool_pct",
                  "whale_prem_pct", "sweep_share_pct", "whale_call_share_pct", "whale_tilt_pct")]
        a(f"| {r.expiry:%Y-%m-%d} | {r.under} | {r.best_mult:.0f}x | {r.move * 100:+.0f}% | " + " | ".join(cells) + " |")
    a("")
    return "\n".join(L)


def main():
    if "--download" in sys.argv:
        download()
        return
    data = pickle.loads(CACHE.read_bytes())
    base = osp.download()
    w = sc.name_weeks(osp.measure(base))
    w = flow_features(w, data)
    res = part2(w)
    ev = w[w.best_mult >= 10]
    view = events_view(w, set(zip(ev.under, ev.expiry)))
    top = w.sort_values("best_mult", ascending=False).head(12)
    dva = direction_vs_average(w)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(write(w, res, view, top, dva))
    print(dva.round(3).to_string(index=False))
    pd.set_option("display.width", 250)
    print(res[["measure", "flagged", "share", "big_flag", "big_rest", "t", "big_flag_h1", "big_rest_h1", "big_flag_h2",
               "big_rest_h2", "ret", "ret_rest", "ret_h1", "ret_h2", "ret_wo_best", "passes"]].round(3).to_string(index=False))
    print(view.round(3).to_string(index=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
