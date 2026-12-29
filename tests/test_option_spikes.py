import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import option_spikes as osp  # noqa: E402


def test_weekly_expiry_is_last_trading_day_of_the_week():
    idx = pd.bdate_range("2024-03-25", "2024-04-05").drop(pd.Timestamp("2024-03-29"))  # Good Friday
    assert [d.strftime("%Y-%m-%d") for d in osp.weekly_expiries(idx)] == ["2024-03-28", "2024-04-05"]


def test_nearest_strike():
    assert osp.nearest([95, 100, 105], 103.9) == 105
    assert osp.nearest([], 100) is None


def _data(end_close, split=False, spike_high=108.0):
    idx = pd.bdate_range("2024-03-01", "2024-03-08")
    closes = [100.0] * len(idx)
    closes[-1] = end_close
    if split:
        closes[2:] = [c / 10 for c in closes[2:]]
    st = pd.DataFrame({"o": closes, "h": closes, "l": closes, "c": closes, "v": 1}, index=idx)
    st.loc[idx[3], "h"] = spike_high                      # the stock's high on the option's best day
    c = {"under": "X", "side": "call", "otm": 0.05, "strike": 105.0, "symbol": "C", "entry": idx[0],
         "expiry": idx[-1], "spot": 100.0}
    bars = [{"t": f"{d:%Y-%m-%d}T05:00:00Z", "c": 0.50, "h": 0.60 if d != idx[3] else 4.0, "v": 10} for d in idx]
    return {"stocks": {"X": st}, "contracts": [c], "bars": {"C": bars}, "earnings": {}}


def test_measure_values_the_option_at_expiry_and_its_best_trade():
    r = osp.measure(_data(110.0)).iloc[0]
    assert r.value == 5.0 and r.mult == 10.0          # bought at $0.50, worth $5 at expiry
    assert r.best_mult == 8.0                         # best trade $4.00 during the week
    assert osp.capped(osp.measure(_data(110.0)), 3)[0] == 2.0   # touched 3x -> sold at 3x


def test_split_weeks_are_skipped():
    assert osp.measure(_data(110.0, split=True)).empty


def test_a_print_the_stock_couldnt_support_is_dropped():
    # stock never got above 100 on the spike day: $4.00 on a 105 call bought at $0.50 is a bad print
    r = osp.measure(_data(110.0, spike_high=100.0)).iloc[0]
    assert r.best_mult < 8.0
