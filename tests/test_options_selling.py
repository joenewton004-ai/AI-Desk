import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import options_selling as os_  # noqa: E402


def test_third_friday_and_cycles():
    idx = pd.bdate_range("2024-01-01", "2024-04-30")
    tf = os_.third_fridays(idx)
    assert [d.strftime("%Y-%m-%d") for d in tf] == ["2024-01-19", "2024-02-16", "2024-03-15", "2024-04-19"]
    cyc = os_.cycles(idx)
    assert cyc[0] == (pd.Timestamp("2024-01-22"), pd.Timestamp("2024-02-16"))


def test_occ_symbol():
    assert os_.occ(pd.Timestamp("2024-01-19"), "call", 470) == "SPY240119C00470000"


def test_short_put_keeps_premium_when_spy_rises_and_loses_when_it_falls():
    idx = pd.bdate_range("2024-01-01", "2024-02-29")
    cyc = os_.cycles(idx)[:1]
    entry, expiry = cyc[0]
    def run(end_price):
        df = pd.DataFrame({"spy": 100.0, "spy_adj": 100.0, "vix": 20.0, "irx": 0.0}, index=idx)
        df.loc[expiry, ["spy", "spy_adj"]] = end_price
        return os_.month_returns(df, cyc, {}, 0.0).iloc[0]
    up, down = run(110.0), run(80.0)
    assert up["P100"] > 0 and up["P100"] < 0.05          # keeps the premium only
    assert down["P100"] < -0.15                          # pays ~20 less the premium
    assert down["SPREAD"] >= -0.10 - 1e-9                # 2 spreads of width 5: max loss 10%
    assert up["CC100"] < up["SPY"] and down["CC100"] > down["SPY"]
