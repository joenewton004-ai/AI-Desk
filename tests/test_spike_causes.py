import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import spike_causes as sc  # noqa: E402


def test_expanding_pct_uses_only_past_values():
    x = pd.Series([1.0, 2, 3, 4, 5, 0.5, 9])
    p = sc.expanding_pct(x, min_n=3)
    assert p.iloc[:3].isna().all()                  # fewer than 3 past values
    assert p.iloc[3] == 1.0 and p.iloc[5] == 0.0    # 4 beats all 3 earlier values; 0.5 beats none
    y = x.copy()
    y.iloc[6] = -100                                # changing the future leaves the past alone
    assert sc.expanding_pct(y, min_n=3).iloc[:6].equals(p.iloc[:6])


def test_kind_rule():
    assert sc.kind("SPY", 0.05, 0.0, 0.0) == "market-wide"
    assert sc.kind("AAPL", 0.10, 0.06, 0.0) == "market-wide"        # market explains 60%
    assert sc.kind("NVDA", 0.10, 0.02, 0.04) == "sector (chips)"    # market + chips 60%
    assert sc.kind("COIN", -0.20, -0.02, -0.09) == "crypto"
    assert sc.kind("AMD", 0.30, 0.02, 0.01) == "stock-specific"
    assert sc.kind("AAPL", -0.10, 0.03, 0.0) == "stock-specific"    # market went the other way


def _contracts(move):
    entry, expiry = pd.Timestamp("2024-03-01"), pd.Timestamp("2024-03-08")
    rows = []
    for side in ("call", "put"):
        for m in (0.02, 0.05, 0.10):
            rows.append({"under": "X", "entry": entry, "expiry": expiry, "spot": 100.0, "move": move,
                         "earnings": False, "side": side, "otm": m, "iv": 0.5, "volume": 10,
                         "price": 1.0 if m == 0.05 else 2.0, "mult": 1.0,
                         "value": (100 * (1 + move) - 105) if (side == "call" and m == 0.05) else 0.0})
    return pd.DataFrame(rows)


def test_name_week_strangle_and_surprise():
    w = sc.name_weeks(_contracts(0.16)).iloc[0]
    assert abs(w.strangle5 - (11.0 / (2.0 + 2 * sc.SPREAD) - 1)) < 1e-12   # call worth $11; two legs at $1 + spread
    assert abs(w.call5 - (11.0 / (1.0 + sc.SPREAD) - 1)) < 1e-12 and w.put5 == -1
    implied = 0.5 * np.sqrt(7 / 365)                                        # ~6.9% priced for the week
    assert abs(w.z - np.log(1.16) / implied) < 1e-12 and w.big              # z ~2.1
    assert not sc.name_weeks(_contracts(0.08)).iloc[0].big                  # z ~1.1


def _weeks(n=40, seed=0):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2023-01-02", periods=400)
    c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.02, len(days)))), index=days)
    px = pd.DataFrame({"o": c, "h": c, "l": c, "c": c, "v": rng.integers(1_000, 2_000, len(days)).astype(float)})
    entries = days[200:200 + 5 * n:5]
    w = pd.DataFrame({"under": "X", "entry": entries, "expiry": entries + pd.offsets.BDay(5),
                      "iv": rng.uniform(0.3, 0.6, n), "iv_put5": rng.uniform(0.3, 0.7, n),
                      "iv_call5": rng.uniform(0.3, 0.6, n), "opt_volume": rng.integers(100, 900, n).astype(float),
                      "call_volume": rng.integers(50, 500, n).astype(float),
                      "put_volume": rng.integers(50, 400, n).astype(float), "earnings": False})
    vix = pd.Series(rng.uniform(12, 30, len(days)), index=days)
    data = {"adj": {"X": px}, "vix": vix, "vix3m": vix * 1.05}
    return w, data


def test_features_have_no_lookahead():
    w, data = _weeks()
    f = sc.features(w, data)
    cut = w.entry.iloc[25]
    later = data["adj"]["X"].index > cut
    data2 = {**data, "adj": {"X": data["adj"]["X"].copy()}, "vix": data["vix"].copy()}
    data2["adj"]["X"].loc[later, ["c", "v"]] *= 3.0           # rewrite everything after the cut
    data2["vix"].loc[data2["vix"].index > cut] = 80.0
    data2["vix3m"] = data2["vix"] * 1.05
    w2 = w.copy()
    w2.loc[w2.entry > cut, ["iv", "opt_volume"]] *= 5.0
    f2 = sc.features(w2, data2)
    cols = ["rv20", "squeeze", "mom20", "stock_vol_surge", "opt_vol_surge", "vix", "vix_term", "vix_pct", "iv_pct",
            "iv_rv_pct", "squeeze_pct", "skew_pct", "opt_vol_surge_pct", "stock_vol_surge_pct", "mom_pct"]
    upto = w.entry <= cut
    pd.testing.assert_frame_equal(f.loc[upto, cols], f2.loc[upto, cols])


def test_cluster_t_finds_a_real_difference_and_not_a_fake_one():
    rng = np.random.default_rng(1)
    g = np.repeat(np.arange(200), 5)
    x = rng.random(1000) < 0.3
    y = 0.05 + 0.10 * x + rng.normal(0, 0.1, 1000)
    slope, t = sc.cluster_t(y, x, g)
    assert abs(slope - np.polyfit(x.astype(float), y, 1)[0]) < 1e-12 and t > 5
    assert abs(sc.cluster_t(rng.normal(0, 0.1, 1000), x, g)[1]) < 3


def test_pass_rule_needs_both_halves_and_a_profit():
    n = 400
    entry = pd.Series(pd.date_range("2024-02-02", periods=n, freq="W-FRI"))
    flag = np.arange(n) % 4 == 0
    w = pd.DataFrame({"entry": entry, "expiry": entry + pd.Timedelta(days=7), "x": flag.astype(float),
                      "big": flag & (np.arange(n) % 8 == 0), "strangle5": np.where(flag, 0.5, -0.2)})
    rule = lambda d: d.x > 0
    assert sc.evaluate_measure(w, "x", rule, "strangle")["passes"]
    w2 = w.assign(strangle5=np.where(flag & (w.entry >= sc.HALF), -0.5, w.strangle5))   # loses in the 2nd half
    assert not sc.evaluate_measure(w2, "x", rule, "strangle")["passes"]


def test_catalysts_file_is_complete():
    c = pd.read_csv(sc.CATALYSTS, dtype=str)
    assert list(c.columns) == ["expiry", "names", "direction", "news_type", "scheduled", "cause", "source", "confidence"]
    assert c.notna().all().all()
    assert set(c.scheduled) <= {"yes", "partly", "no"} and set(c.confidence) <= {"high", "medium", "low"}
    assert c.source.str.contains("https?://").all()
    assert pd.to_datetime(c.expiry).dt.dayofweek.isin([3, 4]).all()   # weekly expiries (Thursday before a holiday)
