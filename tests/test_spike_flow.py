import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import spike_causes as sc  # noqa: E402
import spike_flow as sf  # noqa: E402


def test_aggregate_counts_sweeps_whales_and_the_tick_test():
    trades = [
        {"c": "I", "p": 1.00, "s": 10},     # first trade: side unknown
        {"c": "S", "p": 1.10, "s": 300},    # uptick, sweep, $33,000 -> a whale buy
        {"c": "I", "p": 1.10, "s": 5},      # zero tick keeps the last side (buy)
        {"c": "A", "p": 9.99, "s": 999},    # cancelled report: ignored
        {"c": "f", "p": 0.50, "s": 1000},   # multi-leg: counted in volume, not a whale, no tick
        {"c": "I", "p": 1.00, "s": 400},    # downtick, $40,000 -> a whale sell
    ]
    a = sf.aggregate(trades)
    assert a["vol"] == 10 + 300 + 5 + 1000 + 400 and a["trades"] == 5
    assert a["iso_vol"] == 300
    assert a["whale_n"] == 2 and a["whale_prem"] == 33_000 + 40_000
    assert a["whale_signed"] == 33_000 - 40_000


def test_short_interest_is_used_only_after_publication():
    days = pd.bdate_range("2025-01-02", periods=40)
    settle = pd.Series([pd.Timestamp("2025-01-15")])
    avail = sf.si_available(settle, days)[0]
    assert avail == days[days > "2025-01-15"][7]          # the 8th trading day after settlement
    si = pd.DataFrame({"under": "X", "settle": pd.to_datetime(["2024-12-31", "2025-01-15"]),
                       "short": [110.0, 150.0], "prev_short": [100.0, 110.0], "days_to_cover": [1.0, 2.0]})
    entries = pd.DataFrame({"under": "X", "entry": [avail - pd.offsets.BDay(1), avail]})
    got = sf.short_interest_at(si, entries, days)
    assert got.days_to_cover.tolist() == [1.0, 2.0]       # the day before publication still sees the old report
    assert abs(got.si_change.iloc[1] - (150 / 110 - 1)) < 1e-12


def test_daily_files_exclude_the_entry_day():
    s = pd.Series(range(10), index=pd.bdate_range("2025-03-03", periods=10), dtype=float)
    x = sf.before_entry(s, s.index[7])
    assert list(x.index) == list(s.index[2:7])


def _data():
    days = pd.bdate_range("2024-10-01", periods=90)
    raw = {"SPY": pd.DataFrame({"v": np.full(len(days), 1000.0)}, index=days)}
    sv = pd.DataFrame({"date": days, "under": "SPY", "short_vol": 100.0, "finra_vol": 400.0})
    ats = pd.DataFrame({"under": "SPY", "week": pd.to_datetime(["2024-12-02", "2024-12-09"]),
                        "published": pd.to_datetime(["2024-12-23", "2024-12-30"]), "ats_shares": [500.0, 2500.0]})
    si = pd.DataFrame({"under": "SPY", "settle": pd.to_datetime(["2024-11-29"]), "short": [10.0], "prev_short": [8.0],
                       "days_to_cover": [0.5]})
    entry, expiry = pd.Timestamp("2024-12-30"), pd.Timestamp("2025-01-03")
    whale = {("SPY", entry, expiry): [
        {"symbol": "C", "side": "call", "otm": 0.05, "vol": 100, "trades": 3, "iso_vol": 40, "whale_n": 1,
         "whale_prem": 30_000.0, "whale_signed": 30_000.0},
        {"symbol": "P", "side": "put", "otm": 0.05, "vol": 100, "trades": 2, "iso_vol": 10, "whale_n": 1,
         "whale_prem": 10_000.0, "whale_signed": -10_000.0}]}
    w = pd.DataFrame({"under": ["SPY"], "entry": [entry], "expiry": [expiry]})
    return w, {"raw": raw, "sv": sv, "ats": ats, "si": si, "whale": whale}


def test_flow_features_use_only_public_values():
    w, data = _data()
    f = sf.flow_features(w, data).iloc[0]
    assert f.short_vol_share == 0.25 and f.off_exchange == 0.4
    assert f.dark_pool == 500.0 / 5000.0           # the week published ON the entry day is not used yet
    assert f.days_to_cover == 0.5 and abs(f.si_change - 0.25) < 1e-12
    assert f.whale_prem == 40_000 and f.whale_call_share == 0.75
    assert abs(f.whale_tilt - (30_000 - (-10_000)) / 40_000) < 1e-12
    assert abs(f.sweep_share - 50 / 200) < 1e-12
    data["sv"].loc[data["sv"].date == w.entry[0], ["short_vol", "finra_vol"]] = [400.0, 400.0]   # the entry day itself
    assert sf.flow_features(w, data).iloc[0].short_vol_share == 0.25


def test_directional_ticket_from_a_function():
    w = pd.DataFrame({"x": [0.9, 0.1, 0.5], "call5": [1.0, 2.0, 3.0], "put5": [-1.0, -2.0, -3.0],
                      "strangle5": [0.0, 0.0, 0.0]})
    r = sc.trade_return(w, lambda d: d.x >= 0.8)
    assert r.tolist() == [1.0, -2.0, -3.0]
    assert sc.trade_return(w, "strangle").tolist() == [0.0, 0.0, 0.0]


def test_whale_download_fills_the_cache_dict_in_place(monkeypatch):
    entry, expiry = pd.Timestamp("2024-03-01"), pd.Timestamp("2024-03-08")
    base = {"contracts": [{"under": "X", "side": "call", "otm": 0.05, "symbol": "C1", "entry": entry, "expiry": expiry},
                          {"under": "X", "side": "put", "otm": 0.05, "symbol": "P1", "entry": entry, "expiry": expiry}]}
    monkeypatch.setattr(sf, "entry_day_trades", lambda symbols, day: {"C1": [{"c": "I", "p": 2.0, "s": 200}]})
    saved = []
    cache = {}
    sf.whale_download(base, cache, lambda: saved.append(len(cache)), workers=1)
    assert saved and saved[-1] == 1                      # saved after the week was stored
    rows = cache[("X", entry, expiry)]
    assert {r["symbol"]: r["whale_prem"] for r in rows} == {"C1": 40_000.0, "P1": 0.0}
