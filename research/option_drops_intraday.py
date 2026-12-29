"""Trading options after a sharp fall WITHIN THE DAY, on minute bars (owner's request, 2026-12-29: "test it on the
minute bars", after research/option_drops.py tested day-to-day falls).

DATA: the same 8,921 weekly options as option_drops (picked 4 weeks before expiry, 2%/5%/10% out of the money, calls
and puts, on SPY QQQ NVDA TSLA AAPL AMD META AMZN PLTR COIN, Feb 2024 - Dec 2026): every 1-minute bar of their lives
(Alpaca option trades, regular hours; Alpaca keeps no historical quotes), and 1-minute stock bars (raw prices, so the
strikes match).

EVENT, fixed before running - DOWN 50% ON THE DAY: the first minute between 9:45am and 3:00pm New York when the option's
  minute VWAP is at least 50% below yesterday's closing price (the VWAP of yesterday's trades from 3:30pm to 4pm).
  Filters, all known at that minute: yesterday's closing price at least $0.20 (from 10+ contracts); 100+ contracts
  traded yesterday; 20+ traded today up to that minute; the price at least $0.05. Expiry days are included.
  Check (reported, not needed to pass) - PLUNGE: the first minute (same window and filters) when the minute VWAP is at
  least 50% below its highest minute VWAP of the previous 60 minutes.
TRADE: buy at the VWAP of the next minute with trades (within 5 minutes) + $0.02 a share; sell 60 minutes later at the
  VWAP of the first minute with trades from then on - $0.02 (main). Also 15 and 30 minutes, the close (3:45-4pm VWAP)
  and the next morning (9:30-9:45am VWAP; the expiry value if it expired that day) - descriptive. A seller gets the
  mirror image (per $ of premium received). Costs are also shown at $0.05 a share.
BASELINE: the same options on days without such a fall, bought the same way at 10:00, 10:30, ... 3:00pm (20+ contracts
  traded by then), in the same cell: stock, call or put, distance out of the money at entry (bins as option_drops),
  trading days left (expiry day, 1-2, 3-4, 5-9, 10+), time of day (before 11am, 11am-1pm, after 1pm) and half.
PASS RULE (calls and puts together, 60-minute hold), as option_drops: BUY (bounce) passes if excess > 0 with t >= 2
  (standard errors clustered by date), > 0 in both halves (2024-02 - 2025-06, 2025-07 - 2026-12), and buying makes money
  after costs in both halves; SELL (keeps falling) passes if excess < 0 with t <= -2, < 0 in both halves, and selling
  makes money after costs in both halves.
NOTE ADDED AFTER THE FIRST RUN (2026-12-29): the baseline as written drops every entry on a day the option fell at any
  time, including entries made BEFORE the fall. That uses the rest of the day: it leaves out the comparison trades that
  were about to crash, so the baseline looks better than it was. The report adds a point-in-time baseline (drops only
  entries made at or after that day's first fall minute; `clean_base(pit=True)`) and the descriptive tables use it.
  The pre-registered verdict is reported unchanged next to it.

Run: python research/option_drops_intraday.py --download   (~16M option minute bars + stock minute bars, ~15 min;
     cached in data/backtest/option_1m/)
     python research/option_drops_intraday.py              -> research/output/option_drops_intraday.md
"""
from __future__ import annotations

import pickle
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import option_drops as od  # noqa: E402
import option_spikes as osp  # noqa: E402

DIR = ROOT / "data" / "backtest" / "option_1m"
OUT = ROOT / "research" / "output" / "option_drops_intraday.md"
NY = "America/New_York"
OPEN, CLOSE = 570, 960                 # minutes after midnight: 9:30am, 4pm
FIRST, LAST = 585, 900                 # trigger window: 9:45am - 3pm
REF_FROM = 930                         # yesterday's closing price: VWAP of 3:30-4pm
CLOSE_FROM = 945                       # 'the close' exit: VWAP of 3:45-4pm
NEXT_TO = 585                          # next-morning exit: VWAP of 9:30-9:45am
DROP, PLUNGE_WIN = 0.50, 60
MIN_REF, MIN_REF_VOL, MIN_PREV_VOL, MIN_TODAY_VOL, MIN_PX = 0.20, 10, 100, 20, 0.05
ENTRY_WAIT = 5
HOLD, HOLDS = 60, (15, 30, 60)
BASE_TIMES = tuple(range(600, 901, 30))   # 10:00am ... 3:00pm
SPREAD, SPREAD_HI = od.SPREAD, od.SPREAD_HI
LEFT_EDGES = [0, 1, 3, 5, 10, 1000]
LEFT_LABELS = ["expiry day", "1-2", "3-4", "5-9", "10+"]
TOD_EDGES = [0, 660, 780, 1440]
TOD_LABELS = ["before 11am", "11am-1pm", "after 1pm"]
CELL = ["under", "side", "mny", "left_bin", "tod", "half"]


# ---------------- downloads ----------------
def _minutes(ts: list[str]) -> np.ndarray:
    """ISO UTC timestamps -> minutes since 1970 on the New York wall clock (int32; day = m // 1440)."""
    t = pd.to_datetime(ts, utc=True).tz_convert(NY).tz_localize(None)
    return t.values.astype("datetime64[m]").astype(np.int64).astype(np.int32)


def _compact(bars: list[dict], cols=("vw", "v")) -> tuple:
    m = _minutes([b["t"] for b in bars])
    keep = (m % 1440 >= OPEN) & (m % 1440 < CLOSE)
    out = [m[keep]]
    for c in cols:
        out.append(np.array([b[c] for b in bars], dtype=np.float32 if c != "v" else np.int32)[keep])
    order = np.argsort(out[0], kind="stable")
    return tuple(a[order] for a in out)


def option_minutes(s, symbols, start, end) -> dict[str, tuple]:
    rows: dict = {}
    tok = None
    while True:
        p = {"symbols": ",".join(symbols), "timeframe": "1Min", "start": f"{start:%Y-%m-%d}",
             "end": f"{end:%Y-%m-%d}T23:59:59Z", "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = osp._get(s, f"{osp.DATA}/v1beta1/options/bars", p)
        for sym, v in (j.get("bars") or {}).items():
            rows.setdefault(sym, []).extend(v)
        tok = j.get("next_page_token")
        if not tok:
            return {sym: _compact(v) for sym, v in rows.items() if v}


def stock_minutes(s, u) -> tuple:
    rows, tok = [], None
    while True:
        p = {"symbols": u, "timeframe": "1Min", "start": osp.START, "end": f"{osp.END}T23:59:59Z", "adjustment": "raw",
             "feed": "sip", "limit": 10000}
        if tok:
            p["page_token"] = tok
        j = osp._get(s, f"{osp.DATA}/v2/stocks/bars", p)
        rows += (j.get("bars") or {}).get(u, [])
        tok = j.get("next_page_token")
        if not tok:
            return _compact(rows, cols=("c",))


def _group_file(entry, expiry) -> Path:
    return DIR / f"{entry:%Y%m%d}_{expiry:%Y%m%d}.pkl"


def download():
    DIR.mkdir(parents=True, exist_ok=True)
    data = pickle.loads(od.CACHE.read_bytes())       # contracts from option_drops (run its --download first)
    groups: dict = {}
    for c in data["contracts"]:
        groups.setdefault((c["entry"], c["expiry"]), []).append(c["symbol"])
    sess = [osp._session() for _ in range(4)]
    todo = [k for k in sorted(groups) if not _group_file(*k).exists()]
    print(f"option minute bars: {len(groups) - len(todo)} of {len(groups)} groups cached", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        futs = {ex.submit(option_minutes, sess[i % 4], groups[k], *k): k for i, k in enumerate(todo)}
        for n, f in enumerate(as_completed(futs), 1):
            _group_file(*futs[f]).write_bytes(pickle.dumps(f.result()))
            if n % 10 == 0:
                print(f"  {n}/{len(todo)} groups, {(time.time() - t0) / 60:.1f} min", flush=True)
    sf = DIR / "stocks.pkl"
    if not sf.exists():
        with ThreadPoolExecutor(4) as ex:
            res = dict(zip(osp.UNDER, ex.map(lambda iu: stock_minutes(sess[iu[0] % 4], iu[1]), enumerate(osp.UNDER))))
        sf.write_bytes(pickle.dumps(res))
        print("stock minute bars:", {u: len(v[0]) for u, v in res.items()}, flush=True)


# ---------------- scanning (each decision uses only trades up to that minute) ----------------
def _day(d: pd.Timestamp) -> int:
    return int(d.value // 86_400_000_000_000)


def _vwap(p: np.ndarray, v: np.ndarray) -> float:
    tot = float(v.sum())
    return float((p * v).sum() / tot) if tot > 0 else float("nan")


def price_at(tm: np.ndarray, tp: np.ndarray, target: int) -> float:
    """Price for an order sent at minute `target`: the first trade from then on that day, else the day's last trade."""
    q = int(np.searchsorted(tm, target, "left"))
    return float(tp[q]) if q < len(tm) else float(tp[-1])


def prior_high(tm: np.ndarray, tp: np.ndarray, win: int = PLUNGE_WIN) -> np.ndarray:
    """For each traded minute: the highest minute VWAP of the previous `win` minutes, not counting that minute."""
    dense = np.full(CLOSE - OPEN, np.nan)
    dense[tm - OPEN] = tp
    hi = pd.Series(dense).rolling(win, min_periods=1).max().shift(1).to_numpy()
    return hi[tm - OPEN]


def stock_before(sm: np.ndarray, sp: np.ndarray, minute: int) -> float:
    """The stock's last minute close before `minute` on the same day."""
    i = int(np.searchsorted(sm, minute, "left")) - 1
    return float(sp[i]) if i >= 0 and sm[i] // 1440 == minute // 1440 else float("nan")


def _trade(tm, tp, k, close_px, nxt) -> dict:
    t = int(tm[k])
    out = {f"x{h}": price_at(tm, tp, t + h) for h in HOLDS}
    out.update({"xclose": close_px, "xnext": nxt[0], "atexp_next": nxt[1], "entry": float(tp[k]), "entry_min": t,
                "later_max": float(tp[k:].max())})
    return out


def scan(c: dict, arr: tuple, stk: tuple, days: pd.DatetimeIndex, close: np.ndarray, value: float):
    """One option's life -> (falls found, baseline entries). `close` = the stock's daily closes on `days`."""
    m, vw, v = arr
    sm, sp = stk
    ids = np.array([_day(d) for d in days], dtype=np.int64)
    starts, ends = np.searchsorted(m, ids * 1440), np.searchsorted(m, (ids + 1) * 1440)
    mod = (m % 1440).astype(np.int64)
    k_, call, n = float(c["strike"]), c["side"] == "call", len(days)
    sign = 1.0 if call else -1.0
    events, base = [], []
    for j in range(1, n):
        a0, b0, a, b = starts[j - 1], ends[j - 1], starts[j], ends[j]
        if b0 == a0 or b == a or v[a0:b0].sum() < MIN_PREV_VOL:
            continue
        late = mod[a0:b0] >= REF_FROM
        if v[a0:b0][late].sum() < MIN_REF_VOL:
            continue
        ref = _vwap(vw[a0:b0][late].astype(float), v[a0:b0][late])
        if ref < MIN_REF:
            continue
        tm, tp, tv = mod[a:b], vw[a:b].astype(float), v[a:b]
        cum = np.cumsum(tv)
        ok = (tm >= FIRST) & (tm <= LAST) & (cum >= MIN_TODAY_VOL) & (tp >= MIN_PX)
        with np.errstate(invalid="ignore"):
            hits = {"main": np.flatnonzero(ok & (tp <= (1 - DROP) * ref)),
                    "plunge": np.flatnonzero(ok & (tp <= (1 - DROP) * prior_high(tm, tp)))}
        left, day0 = n - 1 - j, int(ids[j]) * 1440
        if left == 0:
            nxt = (value, True)
        elif ends[j + 1] > starts[j + 1]:
            a2, b2 = starts[j + 1], ends[j + 1]
            early = mod[a2:b2] < NEXT_TO
            nxt = (_vwap(vw[a2:b2][early].astype(float), v[a2:b2][early]) if early.any() else float(vw[a2]), False)
        else:
            nxt = (float("nan"), False)
        cm = tm >= CLOSE_FROM
        close_px = _vwap(tp[cm], tv[cm]) if cm.any() else float(tp[-1])
        flags = {f"day_{kind}": len(ix) > 0 for kind, ix in hits.items()}
        first = {kind: int(tm[ix[0]]) if len(ix) else NO_FALL for kind, ix in hits.items()}
        for kind, ix in hits.items():
            if not len(ix):
                continue
            i = int(ix[0])                            # the first minute it happened that day
            if i + 1 >= len(tm) or tm[i + 1] > tm[i] + ENTRY_WAIT:
                continue                              # no trade within 5 minutes: no fill
            r = _trade(tm, tp, i + 1, close_px, nxt)
            s_in = stock_before(sm, sp, day0 + r["entry_min"])
            events.append({"kind": kind, "under": c["under"], "side": c["side"], "strike": k_, "symbol": c["symbol"],
                           "expiry": c["expiry"], "date": days[j], "left": left, "ref": ref, "trig_min": int(tm[i]),
                           "trig_px": float(tp[i]), "otm": (k_ / s_in - 1) * sign if s_in == s_in else np.nan,
                           "stock_by_trigger": (stock_before(sm, sp, day0 + int(tm[i]) + 1) / close[j - 1] - 1) * sign,
                           "stock_after": (stock_before(sm, sp, day0 + r["entry_min"] + HOLD) / s_in - 1) * sign,
                           "recovered": r["later_max"] >= ref, **r})
        for t in BASE_TIMES:
            i = int(np.searchsorted(tm, t, "right")) - 1
            if i < 0 or cum[i] < MIN_TODAY_VOL or tp[i] < MIN_PX or i + 1 >= len(tm) or tm[i + 1] > t + ENTRY_WAIT:
                continue
            r = _trade(tm, tp, i + 1, close_px, nxt)
            s_in = stock_before(sm, sp, day0 + r["entry_min"])
            base.append((days[j], left, (k_ / s_in - 1) * sign if s_in == s_in else np.nan, r["entry"], r["entry_min"],
                         r["x15"], r["x30"], r["x60"], r["xclose"], r["xnext"], r["atexp_next"], flags["day_main"],
                         flags["day_plunge"], t, first["main"], first["plunge"]))
    return events, base


BASE_COLS = ["date", "left", "otm", "entry", "entry_min", "x15", "x30", "x60", "xclose", "xnext", "atexp_next",
             "day_main", "day_plunge", "base_t", "trig_main", "trig_plunge"]
NO_FALL = 10_000        # trig_* when the option didn't fall that day


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    data = pickle.loads(od.CACHE.read_bytes())
    stocks = pickle.loads((DIR / "stocks.pkl").read_bytes())
    cal = data["stocks"]["SPY"].index
    groups: dict = {}
    for c in data["contracts"]:
        groups.setdefault((c["entry"], c["expiry"]), []).append(c)
    events, bases = [], []
    for (entry, expiry), cs in sorted(groups.items()):
        bars = pickle.loads(_group_file(entry, expiry).read_bytes())
        days = cal[(cal >= entry) & (cal <= expiry)]
        for c in cs:
            if c["symbol"] not in bars:
                continue
            close = data["stocks"][c["under"]].c.reindex(days)
            if close.isna().any() or od.split_inside(close, data["adj"][c["under"]]):
                continue                              # a stock split during the option's life (NVDA, June 2024)
            s_exp = float(close.iloc[-1])
            value = max(s_exp - c["strike"], 0.0) if c["side"] == "call" else max(c["strike"] - s_exp, 0.0)
            ev, ba = scan(c, bars[c["symbol"]], stocks[c["under"]], days, close.to_numpy(float), value)
            events += ev
            if ba:
                b = pd.DataFrame(ba, columns=BASE_COLS)
                b["under"], b["side"] = c["under"], c["side"]
                bases.append(b)
    return add_cols(pd.DataFrame(events)), add_cols(pd.concat(bases, ignore_index=True))


def add_cols(d: pd.DataFrame) -> pd.DataFrame:
    d["half"] = np.where(d.date < od.HALF, 1, 2)
    d["mny"] = pd.cut(d.otm, od.MNY_EDGES, labels=od.MNY_LABELS, right=False)
    d["left_bin"] = pd.cut(d.left, LEFT_EDGES, labels=LEFT_LABELS, right=False)
    d["tod"] = pd.cut(d.entry_min, TOD_EDGES, labels=TOD_LABELS, right=False)
    for tag, sp in (("", SPREAD), ("_hi", SPREAD_HI), ("_gross", 0.0)):     # _gross = before costs
        prem = (d.entry - sp).to_numpy(float)
        for h in [*HOLDS, "close", "next"]:
            px = d[f"x{h}"].to_numpy(float)
            at = d.atexp_next.to_numpy(bool) if h == "next" else np.zeros(len(d), bool)
            d[f"buy{h}{tag}"] = np.where(at, px, np.maximum(px - sp, 0.0)) / (d.entry + sp) - 1
            with np.errstate(divide="ignore", invalid="ignore"):
                d[f"sell{h}{tag}"] = np.where(prem >= od.MIN_PREM, (prem - np.where(at, px, px + sp)) / prem,
                                              np.nan)
    return d


# ---------------- tests of the rules ----------------
def clean_base(base: pd.DataFrame, kind: str, pit: bool) -> pd.DataFrame:
    """Baseline entries not in a fall. As pre-registered (pit=False): only days without a fall at all - but that uses
    the rest of the day (an entry at 10am on a day the option crashes at noon is dropped). pit=True keeps entries
    made before that day's fall, so it uses only what was known at the entry."""
    return base[base[f"trig_{kind}"] > base.base_t] if pit else base[~base[f"day_{kind}"]]


def excess(ev: pd.DataFrame, base: pd.DataFrame, kind: str, col: str, pit: bool = False) -> pd.Series:
    """Each fall's return minus the average baseline entry in its cell (see clean_base)."""
    b = clean_base(base, kind, pit)
    cell = b.groupby(CELL, observed=True)[col].agg(["mean", "count"])
    m = ev[CELL].join(cell, on=CELL)
    return pd.Series(np.where(m["count"] >= od.MIN_CELL, ev[col] - m["mean"], np.nan), index=ev.index)


def summary(ev: pd.DataFrame, base: pd.DataFrame, kind: str, h, tag: str = "") -> dict:
    col = f"buy{h}{tag}"
    ex = excess(ev, base, kind, col)
    out = {"n": len(ev), "dates": ev.date.nunique(), "matched": float(ex.notna().mean())}
    out["buy"], out["buy_t"] = od.mean_t(ev[col], ev.date)
    out["ex"], out["ex_t"] = od.mean_t(ex, ev.date)
    out["sell"], _ = od.mean_t(ev[f"sell{h}{tag}"], ev.date)
    out["buy_med"], out["up"] = ev[col].median(), float((ev[col] > 0).mean())
    out["sell_med"], out["sell_up"] = ev[f"sell{h}{tag}"].median(), float((ev[f"sell{h}{tag}"] > 0).mean())
    for half in (1, 2):
        g = ev[ev.half == half]
        out[f"buy_h{half}"], out[f"sell_h{half}"] = g[col].mean(), g[f"sell{h}{tag}"].mean()
        out[f"ex_h{half}"], out[f"n_h{half}"] = ex[g.index].mean(), len(g)
    out["base_buy"] = clean_base(base, kind, False)[col].mean()
    exp = excess(ev, base, kind, col, pit=True)
    out["ex_pit"], out["ex_pit_t"] = od.mean_t(exp, ev.date)
    for half in (1, 2):
        out[f"ex_pit_h{half}"] = exp[ev.index[ev.half == half]].mean()
    out["base_buy_pit"] = clean_base(base, kind, True)[col].mean()
    return out


def passes_pit(r: dict) -> tuple[bool, bool]:
    return od.passes({**r, "ex": r["ex_pit"], "ex_t": r["ex_pit_t"], "ex_h1": r["ex_pit_h1"], "ex_h2": r["ex_pit_h2"]})


def group_table(ev: pd.DataFrame, base: pd.DataFrame, by: str) -> pd.DataFrame:
    ex = excess(ev, base, "main", f"buy{HOLD}", pit=True)
    rows = {}
    for key, g in ev.groupby(by, observed=True):
        m, t = od.mean_t(ex[g.index], g.date)
        rows[key] = {"n": len(g), "share": len(g) / len(ev), "buy": g[f"buy{HOLD}"].mean(), "ex": m, "ex_t": t,
                     "sell": g[f"sell{HOLD}"].mean(), "recovered": g.recovered.mean()}
    return pd.DataFrame(rows).T


def break_even(ev: pd.DataFrame, h=HOLD, costs=(0.0, 0.0025, 0.005, 0.01, 0.015, 0.02)) -> pd.DataFrame:
    """Selling after the fall at different costs a share each way: average return per trade and per contract
    (one contract of each, so cheap options count less)."""
    rows = {}
    for sp in costs:
        prem, cost = ev.entry - sp, ev[f"x{h}"] + sp
        ok = prem >= od.MIN_PREM
        rows[sp] = {"per_trade": ((prem - cost) / prem)[ok].mean(), "per_contract": (prem - cost)[ok].sum() / prem[ok].sum()}
    return pd.DataFrame(rows).T


# ---------------- report ----------------
_p, _r = od._p, od._r


def _hold_label(h) -> str:
    return {"close": "to the close (3:45-4pm)", "next": "to the next morning (9:30-9:45am)"}.get(h, f"{h} minutes")


def write(ev, base, res, hor, groups, top, gross, be) -> str:
    L = []
    a = L.append
    main = ev[ev.kind == "main"]
    a("# Trading options after a sharp fall within the day, on minute bars (generated)")
    a("")
    a(f"Options: the option_drops set (weekly options picked 4 weeks before expiry, 2/5/10% out of the money, on "
      f"{', '.join(osp.UNDER)}, {osp.START} to {osp.END}), with 1-minute Alpaca bars (trades; no quotes). Falls were "
      f"found in {main.symbol.nunique():,} options. Baseline: {len(base):,} entries at fixed times (10:00am-3:00pm "
      f"every 30 minutes) on {base.date.nunique()} trading days.")
    a("")
    a(f"DOWN 50% ON THE DAY = the first minute from 9:45am to 3pm when the option's minute VWAP was 50%+ below yesterday's "
      f"closing price (3:30-4pm VWAP): {res['main']['n']:,} cases on {res['main']['dates']} days "
      f"({res['main']['n_h1']:,} in the first half, {res['main']['n_h2']:,} in the second); "
      f"{_r(res['main']['matched'])} have a baseline cell.")
    a("")
    a("## The test (rules fixed before running)")
    a("")
    a(f"Buy at the next minute's VWAP + ${SPREAD:.2f}, sell {HOLD} minutes later at the first trade's VWAP - ${SPREAD:.2f}. "
      f"Excess = vs the same options bought at fixed times on days without such a fall, in the same cell (stock, type, "
      f"distance from the stock price, days left, time of day, half).")
    a("")
    a("| Version | Cases | Buying: average (t) | Median | Made money | 1st / 2nd half | Excess vs baseline (t) | Excess "
      "1st / 2nd half | Selling: average, 1st / 2nd half | Selling won | Buy passes? | Sell passes? |")
    a("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for label, key in (("Down 50%+ on the day (main)", "main"), ("Check: 50%+ below its 60-minute high", "plunge"),
                       (f"Down 50%+ on the day, ${SPREAD_HI:.2f} a share costs", "main_hi")):
        r = res[key]
        b, s = od.passes(r)
        a(f"| {label} | {r['n']:,} | {_p(r['buy'], 1)} ({r['buy_t']:.1f}) | {_p(r['buy_med'], 1)} | {_r(r['up'])} | "
          f"{_p(r['buy_h1'], 1)} / {_p(r['buy_h2'], 1)} | {_p(r['ex'], 1)} ({r['ex_t']:.1f}) | {_p(r['ex_h1'], 1)} / "
          f"{_p(r['ex_h2'], 1)} | {_p(r['sell'], 1)}: {_p(r['sell_h1'], 1)} / {_p(r['sell_h2'], 1)} | "
          f"{_r(r['sell_up'])} | {'**yes**' if b else 'no'} | {'**yes**' if s else 'no'} |")
    b, s = od.passes(res["main"])
    bp, sp_ = passes_pit(res["main"])
    a("")
    a(f"Main result (as pre-registered): buy (bounce) {'PASSES' if b else 'fails'}; sell (keeps falling) "
      f"{'PASSES' if s else 'fails'}. With the point-in-time baseline (below): buy {'PASSES' if bp else 'fails'}; "
      f"sell {'PASSES' if sp_ else 'fails'}.")
    a("")
    a("## The comparison group, two ways")
    a("")
    a("As pre-registered, the baseline left out every entry on a day the option fell at any time - including entries "
      "made BEFORE the fall. That uses the rest of the day: it drops the comparison trades that were about to crash, so "
      "the baseline looks better than it was. The point-in-time baseline drops only entries made at or after that day's "
      "first fall minute (what was known at the entry). Rows before costs show the option's own price change.")
    a("")
    a("| Hold | Costs | After the fall: average (median) | Pre-registered: excess (t) | 1st / 2nd half | Its baseline | "
      "Point in time: excess (t) | 1st / 2nd half | Its baseline |")
    a("|---|---|---|---|---|---|---|---|---|")
    rows = [(h, "none", r) for h, r in gross.items()] + [(HOLD, f"${SPREAD:.2f}", res["main"]),
                                                          (HOLD, f"${SPREAD_HI:.2f}", res["main_hi"])]
    for h, cost, r in rows:
        a(f"| {_hold_label(h)} | {cost} | {_p(r['buy'], 1)} ({_p(r['buy_med'], 1)}) | {_p(r['ex'], 1)} ({r['ex_t']:.1f}) "
          f"| {_p(r['ex_h1'], 1)} / {_p(r['ex_h2'], 1)} | {_p(r['base_buy'], 1)} | {_p(r['ex_pit'], 1)} "
          f"({r['ex_pit_t']:.1f}) | {_p(r['ex_pit_h1'], 1)} / {_p(r['ex_pit_h2'], 1)} | {_p(r['base_buy_pit'], 1)} |")
    a("")
    a(f"Baseline entries: {len(base):,}; the pre-registered rule drops {int(base.day_main.sum()):,} of them, the "
      f"point-in-time rule {int((base.trig_main <= base.base_t).sum()):,}.")
    a("")
    a(f"## Holding for other lengths (after ${SPREAD:.2f} costs; point-in-time baseline)")
    a("")
    a("| Hold | Buying after the fall (median) | Excess vs similar options (t) | Excess 1st / 2nd half | Selling | "
      "Similar options, buying |")
    a("|---|---|---|---|---|---|")
    for h, r in hor.items():
        a(f"| {_hold_label(h)} | {_p(r['buy'], 1)} ({_p(r['buy_med'], 1)}) | {_p(r['ex_pit'], 1)} ({r['ex_pit_t']:.1f}) | "
          f"{_p(r['ex_pit_h1'], 1)} / {_p(r['ex_pit_h2'], 1)} | {_p(r['sell'], 1)} | {_p(r['base_buy_pit'], 1)} |")
    a("")
    a(f"Selling after the fall for {HOLD} minutes at different costs a share each way:")
    a("")
    a("| Cost each way | Average per trade | One contract of each |")
    a("|---|---|---|")
    for sp, r in be.iterrows():
        a(f"| ${sp:.4f} | {_p(r.per_trade, 1)} | {_p(r.per_contract, 1)} |")
    a("")
    a("## What happened after the fall")
    a("")
    big = main[f"buy{HOLD}"] >= 1
    own = main[f"x{HOLD}"] / main.entry - 1
    a(f"- Price when bought: median ${main.entry.median():.2f}; {_r((main.entry < 0.25).mean())} under $0.25 (baseline "
      f"median ${base.entry.median():.2f}). Yesterday's closing price: median ${main.ref.median():.2f}.")
    a(f"- Got back to yesterday's closing price later the same day: {_r(main.recovered.mean())}.")
    a(f"- Doubled or more within {HOLD} minutes: {_r(big.mean(), 1)} after costs ({_r((own >= 1).mean(), 1)} before); "
      f"selling averaged {_p(main.loc[~big, f'sell{HOLD}'].mean(), 1)} without those. Before costs the option's own "
      f"price averaged {_p(own.mean(), 1)} over the {HOLD} minutes, {_p(own[own < 1].mean(), 1)} without the ones that "
      f"doubled. Up 10x or more (after costs): {int((main[f'buy{HOLD}'] >= 9).sum())} cases.")
    a(f"- The stock by the time of the fall, vs yesterday's close, in the option's favour: median "
      f"{_p(main.stock_by_trigger.median(), 1)}. Over the {HOLD} minutes after buying: average "
      f"{_p(main.stock_after.mean(), 2)}, median {_p(main.stock_after.median(), 2)}.")
    a(f"- When it happened: {_r((main.trig_min < 660).mean())} before 11am, {_r((main.trig_min >= 780).mean())} after 1pm.")
    a("")
    for title, g in groups.items():
        a(f"### By {title}")
        a("")
        a(f"| {title.capitalize()} | Cases | Share | Buying for {HOLD} min | Excess vs similar options, point in time "
          f"(t) | Selling | Back to yesterday's close that day |")
        a("|---|---|---|---|---|---|---|")
        for key, r in g.iterrows():
            a(f"| {key} | {int(r.n):,} | {_r(r.share)} | {_p(r.buy, 1)} | {_p(r.ex, 1)} ({r.ex_t:.1f}) | {_p(r.sell, 1)} | "
              f"{_r(r.recovered)} |")
        a("")
    a(f"## The ten biggest {HOLD}-minute rebounds (hindsight - not a rule)")
    a("")
    a("| Day | Option | Down by then | Time | Bought at | 60 minutes later | At the close |")
    a("|---|---|---|---|---|---|---|")
    for r in top.itertuples():
        a(f"| {r.date:%Y-%m-%d} | {r.under} {r.strike:g} {r.side} to {r.expiry:%Y-%m-%d} | "
          f"{_p(r.trig_px / r.ref - 1)} | {r.trig_min // 60}:{r.trig_min % 60:02d} | ${r.entry:.2f} | "
          f"{_p(r.buy60)} | {_p(r.buyclose)} |")
    a("")
    return "\n".join(L)


def main():
    if "--download" in sys.argv:
        download()
        return
    ev, base = build()
    main_ev, plunge = ev[ev.kind == "main"], ev[ev.kind == "plunge"]
    res = {"main": summary(main_ev, base, "main", HOLD), "plunge": summary(plunge, base, "plunge", HOLD),
           "main_hi": summary(main_ev, base, "main", HOLD, "_hi")}
    hor = {h: summary(main_ev, base, "main", h) for h in [*HOLDS, "close", "next"]}
    main_ev = main_ev.assign(type=main_ev.side.map({"call": "calls", "put": "puts"}),
                             trig_tod=pd.cut(main_ev.trig_min, TOD_EDGES, labels=TOD_LABELS, right=False))
    groups = {"type": group_table(main_ev, base, "type"), "trading days left": group_table(main_ev, base, "left_bin"),
              "time of the fall": group_table(main_ev, base, "trig_tod"),
              "distance out of the money when bought": group_table(main_ev, base, "mny")}
    top = main_ev.sort_values(f"buy{HOLD}", ascending=False).head(10)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    gross = {h: summary(main_ev, base, "main", h, "_gross") for h in [*HOLDS, "close"]}
    OUT.write_text(write(ev, base, res, hor, groups, top, gross, break_even(main_ev)))
    for k, r in res.items():
        print(k, {x: (round(y, 3) if isinstance(y, float) else y) for x, y in r.items()}, od.passes(r), passes_pit(r))
    for h, r in hor.items():
        print("hold", h, {x: round(r[x], 3) for x in ("buy", "buy_med", "ex", "ex_t", "ex_pit", "ex_pit_t", "sell")})
    for title, g in groups.items():
        print(title)
        print(g.round(3).to_string())
    print("wrote", OUT)


if __name__ == "__main__":
    main()
