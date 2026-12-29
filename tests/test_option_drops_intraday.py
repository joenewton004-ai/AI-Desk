import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import option_drops_intraday as odi  # noqa: E402

DAYS = pd.bdate_range("2025-03-03", periods=3)           # the last day is expiry
C = {"under": "X", "side": "call", "strike": 105.0, "symbol": "X1", "expiry": DAYS[-1]}


def _arr(bars):
    """bars: (day index, minute of day, vwap, volume) -> the compact arrays the scan reads."""
    m = np.array([odi._day(DAYS[d]) * 1440 + t for d, t, _, _ in bars], dtype=np.int64)
    o = np.argsort(m)
    return (m[o].astype(np.int32), np.array([p for *_, p, _ in bars], np.float32)[o],
            np.array([v for *_, v in bars], np.int32)[o])


def _stock():
    m, p = [], []
    for d in range(3):
        for t in range(570, 960):
            m.append(odi._day(DAYS[d]) * 1440 + t)
            p.append(100.0 if d == 0 or t < 600 else (97.0 if t < 720 else 98.0))
    return np.array(m, np.int32), np.array(p, np.float32)


YESTERDAY = [(0, 930, 1.0, 50), (0, 945, 1.0, 50), (0, 959, 1.0, 50)]
TODAY = [(1, 571, 0.95, 10), (1, 590, 0.80, 10), (1, 600, 0.70, 10), (1, 631, 0.65, 10), (1, 660, 0.45, 10),
         (1, 662, 0.46, 10), (1, 677, 0.50, 10), (1, 700, 0.55, 10), (1, 725, 0.60, 10), (1, 950, 0.40, 10)]
EXPIRY = [(2, 575, 0.30, 10)]
CLOSES = np.array([100.0, 97.0, 96.0])


def _scan(bars):
    return odi.scan(C, _arr(bars), _stock(), DAYS, CLOSES, value=0.0)


def test_price_at_and_prior_high():
    tm, tp = np.array([600, 610, 700]), np.array([1.0, 2.0, 3.0])
    assert odi.price_at(tm, tp, 605) == 2.0 and odi.price_at(tm, tp, 800) == 3.0
    hi = odi.prior_high(tm, tp)
    assert np.isnan(hi[0]) and hi[1] == 1.0 and np.isnan(hi[2])  # at 700 only 640-699 counts: 610 is too early
    hi = odi.prior_high(np.array([600, 650, 700]), tp)
    assert hi[2] == 2.0 and hi[1] == 1.0                         # 650 is inside 700's hour; the minute itself isn't


def test_down_half_on_the_day_is_found_and_traded():
    ev, base = _scan(YESTERDAY + TODAY + EXPIRY)
    assert len(ev) == 1
    e = ev[0]
    assert e["kind"] == "main" and e["date"] == DAYS[1] and e["ref"] == 1.0
    assert e["trig_min"] == 660 and abs(e["trig_px"] - 0.45) < 1e-6
    assert e["entry_min"] == 662 and abs(e["entry"] - 0.46) < 1e-6
    assert abs(e["x15"] - 0.50) < 1e-6 and abs(e["x30"] - 0.55) < 1e-6 and abs(e["x60"] - 0.60) < 1e-6
    assert abs(e["xclose"] - 0.40) < 1e-6 and abs(e["xnext"] - 0.30) < 1e-6 and not e["atexp_next"]
    assert e["left"] == 1 and not e["recovered"]
    assert abs(e["stock_by_trigger"] + 0.03) < 1e-6              # the stock 3% down by 11am, against the call
    assert abs(e["stock_after"] - (98 / 97 - 1)) < 1e-6
    assert abs(e["otm"] - (105 / 97 - 1)) < 1e-6
    assert [b[4] for b in base] == [631, 662, 725]               # baseline entries after 10:30, 11:00 and noon
    assert all(b[11] and not b[12] for b in base)                # flagged as a fall day (excluded from its baseline)


def test_later_prices_do_not_move_the_signal():
    later = [(d, t, (5.0 if t > 662 and d == 1 else p), v) for d, t, p, v in TODAY]
    ev, _ = _scan(YESTERDAY + later + EXPIRY)
    assert ev[0]["trig_min"] == 660 and ev[0]["entry"] == np.float32(0.46) and ev[0]["recovered"]


def test_filters_on_yesterdays_price_and_volume():
    thin = [(0, 930, 1.0, 3), (0, 945, 1.0, 3), (0, 959, 1.0, 3)]   # under 10 contracts in yesterday's last 30 min
    assert _scan(thin + TODAY + EXPIRY) == ([], [])
    cheap = [(0, 930, 0.15, 50), (0, 945, 0.15, 50), (0, 959, 0.15, 50)]
    assert _scan(cheap + TODAY + EXPIRY)[0] == []


def test_plunge_within_an_hour():
    yday = [(0, 930, 0.60, 50), (0, 945, 0.60, 50), (0, 959, 0.60, 50)]
    today = [(1, 571, 1.0, 30), (1, 600, 1.0, 30), (1, 630, 0.45, 10), (1, 632, 0.46, 10), (1, 700, 0.50, 10)]
    ev, _ = _scan(yday + today + EXPIRY)
    assert [e["kind"] for e in ev] == ["plunge"]                 # 0.45 isn't half of yesterday's 0.60
    assert ev[0]["trig_min"] == 630 and ev[0]["entry_min"] == 632


def test_returns_with_costs():
    ev, base = _scan(YESTERDAY + TODAY + EXPIRY)
    d = odi.add_cols(pd.DataFrame(ev))
    sp = odi.SPREAD
    assert abs(d.buy60[0] - ((0.60 - sp) / (0.46 + sp) - 1)) < 1e-5
    assert abs(d.sell60[0] - ((0.46 - sp) - (0.60 + sp)) / (0.46 - sp)) < 1e-5
    assert d.tod[0] == "11am-1pm" and d.left_bin[0] == "1-2"


def test_point_in_time_baseline_keeps_entries_before_the_fall():
    _, base = _scan(YESTERDAY + TODAY + EXPIRY)
    b = pd.DataFrame(base, columns=odi.BASE_COLS)
    assert list(b.base_t) == [630, 660, 720] and set(b.trig_main) == {660}
    assert len(odi.clean_base(b, "main", pit=False)) == 0          # as pre-registered: the whole fall day goes
    assert list(odi.clean_base(b, "main", pit=True).base_t) == [630]   # point in time: only the entry before 11am stays
    assert set(b.trig_plunge) == {odi.NO_FALL}
