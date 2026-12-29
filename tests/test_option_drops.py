import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import option_drops as od  # noqa: E402
from ai_desk.options import black_scholes as bs  # noqa: E402

CAL = pd.bdate_range("2025-03-03", periods=12)
PATH = [2.0, 2.1, 2.0, 0.8, 0.9, 1.0, 1.2, 1.1, 1.0, 0.9, 0.8, 0.5]   # a 60% fall on day 3


def _bars(vw, vol):
    return [{"t": f"{d:%Y-%m-%d}T05:00:00Z", "o": p, "h": p, "l": p, "c": p, "v": v, "n": 10, "vw": p}
            for d, p, v in zip(CAL, vw, vol) if not np.isnan(p)]


def _data(vw=PATH, vol=None, split=False):
    vol = vol or [500] * len(CAL)
    st = pd.DataFrame({"c": 100.0, "vw": 100.0}, index=CAL)
    sy = st.copy()
    if split:
        sy.iloc[6:] = 50.0                                 # 2-for-1: raw prices halve, split-adjusted ones don't
    c = {"under": "X", "side": "call", "otm": 0.05, "strike": 105.0, "symbol": "X1", "entry": CAL[0],
         "expiry": CAL[-1], "spot": 100.0}
    cy = {**c, "under": "Y", "symbol": "Y1"}
    return {"stocks": {"SPY": st, "X": st, "Y": sy}, "adj": {"SPY": st.c, "X": st.c, "Y": st.c}, "contracts": [c, cy],
            "bars": {"X1": _bars(vw, vol), "Y1": _bars(vw, vol) if split else []}}


def test_exit_price_uses_next_trade_or_the_expiry_value():
    vw = np.array([1.0, np.nan, 0.5, np.nan, 0.7])        # index 4 = expiry day
    assert od.exit_price(vw, 1, 0.0) == (0.5, False)       # no trade on the exit day -> the next day with trades
    assert od.exit_price(vw, 3, 0.25) == (0.25, True)      # nothing before expiry -> the expiry value
    assert od.exit_price(vw, 4, 0.25) == (0.25, True)      # the expiry day settles at the expiry value


def test_option_days_flags_the_fall_and_applies_the_filters():
    d = od.option_days(_data(), {"X": [CAL[3] + pd.Timedelta(hours=8)]})
    assert list(d.t) == list(CAL[1:7])                     # 5+ trading days left after t
    ev = d[d.event]
    assert len(ev) == 1
    r = ev.iloc[0]
    assert r.t == CAL[3] and abs(r.r1 + 0.6) < 1e-12
    assert r.entry == 0.9 and r.exit1 == 1.0 and r.exit3 == 1.1 and r.exit5 == 0.9
    assert r.earnings and not d[d.t == CAL[4]].earnings.iloc[0]
    assert abs(r.otm - 0.05) < 1e-12 and r.worthless and not r.recovered and not r.slide


def test_volume_filter_and_split_filter():
    vol = [500] * len(CAL)
    vol[5] = 50                                            # thin day: drops t = day 5 and t = day 6
    d = od.option_days(_data(vol=vol), {})
    assert list(d.t) == list(CAL[1:5])
    d = od.option_days(_data(split=True), {})
    assert set(d.under) == {"X"}                           # the option on the stock that split is skipped


def test_tomorrows_prices_do_not_change_todays_signal():
    vw = PATH.copy()
    vw[4] = 5.0                                            # the day after the fall
    r = od.option_days(_data(vw=vw), {}).set_index("t").loc[CAL[3]]
    assert r.event and abs(r.r1 + 0.6) < 1e-12 and r.entry == 5.0


def test_returns_include_costs_for_buyer_and_seller():
    r = od.option_days(_data(), {}).set_index("t").loc[CAL[3]]
    sp = od.SPREAD
    assert abs(r.buy3 - ((1.1 - sp) / (0.9 + sp) - 1)) < 1e-12
    assert abs(r.sell3 - ((0.9 - sp) - (1.1 + sp)) / (0.9 - sp)) < 1e-12
    assert r.buyx == -1.0 and abs(r.sellx - 1.0) < 1e-12   # expired worthless: no exit cost at expiry


def test_excess_is_against_the_same_cell_only():
    rows = [{"under": "X", "side": "call", "mny": "0-3%", "left_bin": "5-7", "half": 1, "event": False, "ret": 0.1}] * 25
    rows += [{"under": "X", "side": "call", "mny": "0-3%", "left_bin": "5-7", "half": 1, "event": True, "ret": 0.5}] * 2
    rows += [{"under": "X", "side": "put", "mny": "0-3%", "left_bin": "5-7", "half": 1, "event": False, "ret": 9.0}] * 5
    rows += [{"under": "X", "side": "put", "mny": "0-3%", "left_bin": "5-7", "half": 1, "event": True, "ret": 0.5}]
    ex = od.excess(pd.DataFrame(rows), "event", "ret")
    assert np.allclose(ex.iloc[:2], 0.4) and np.isnan(ex.iloc[2])   # thin cell (5 < 20 baseline days) -> NaN


def test_mean_t_matches_the_usual_t_for_independent_days():
    x = pd.Series([0.3, -0.1, 0.5, 0.2, -0.4, 0.6])
    m, t = od.mean_t(x, pd.Series(range(6)))
    assert abs(t - x.mean() / (x.std(ddof=1) / np.sqrt(6))) < 1e-12 and abs(m - x.mean()) < 1e-12


def test_decompose_adds_up_to_the_price_change():
    t_prev, t = pd.Timestamp("2025-03-03"), pd.Timestamp("2025-03-04")
    exp = pd.Timestamp("2025-03-28")
    t0, t1 = ((exp - t_prev).days + 0.25) / 365, ((exp - t).days + 0.25) / 365
    prev = bs.price("call", 100, 105, t0, 0.50, od.osp.RATE)
    cur = bs.price("call", 96, 105, t1, 0.35, od.osp.RATE)
    r = pd.Series({"side": "call", "strike": 105.0, "t_prev": t_prev, "t": t, "expiry": exp, "prev": prev,
                   "cur": cur, "s_prev": 100.0, "s_cur": 96.0})
    p = od.decompose(r)
    assert abs(p["stock"] + p["time"] + p["vol"] - (cur - prev)) < 1e-4
    assert p["stock"] < 0 and p["vol"] < 0 and p["time"] < 0
    assert abs(p["iv0"] - 0.50) < 1e-3 and abs(p["iv1"] - 0.35) < 1e-3


@pytest.mark.parametrize("ex_t,h1,h2,b1,b2,ok", [(2.1, 0.1, 0.1, 0.1, 0.1, True), (1.9, 0.1, 0.1, 0.1, 0.1, False),
                                                  (2.1, 0.1, -0.1, 0.1, 0.1, False), (2.1, 0.1, 0.1, 0.1, -0.1, False)])
def test_buy_pass_rule(ex_t, h1, h2, b1, b2, ok):
    r = {"ex_t": ex_t, "ex_h1": h1, "ex_h2": h2, "buy_h1": b1, "buy_h2": b2, "sell_h1": -1, "sell_h2": -1}
    assert od.passes(r) == (ok, False)
