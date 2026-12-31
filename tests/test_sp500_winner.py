import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import sp500_winner as sw  # noqa: E402

ME = pd.date_range("2008-06-30", "2011-12-31", freq="ME")


def _data():
    """Four companies and one that no longer trades. AAA doubles in the second half of 2010 and pays a dividend in
    June 2011 (adjusted closes are 5% lower before it); CCC rises 50% and lost money in 2009; NEW lists in June 2010."""
    close = pd.DataFrame(10.0, index=ME, columns=["AAA", "BBB", "CCC", "NEW"])
    close.loc["2010-07-31":, "AAA"] = 20.0
    close.loc["2011-01-31":, "AAA"] = 21.0
    close.loc["2011-12-31", "AAA"] = 22.8
    close.loc["2010-07-31":, "CCC"] = 15.0
    close.loc[:"2010-05-31", "NEW"] = np.nan
    adj = close.copy()
    adj.loc[:"2011-05-31", "AAA"] *= 0.95
    floats = pd.DataFrame([(1, "Triple A Inc", "2010-06-30", 10e9), (2, "Double B Corp", "2010-06-30", 15e9),
                           (3, "Cee Co", "2010-06-30", 5e9), (4, "New Co", "2010-06-30", 50e9),
                           (5, "Gone Corp", "2010-06-30", 30e9)], columns=["cik", "entityName", "end", "val"])
    floats["end"] = pd.to_datetime(floats.end)
    headers = {1: {"name": "Triple A Inc", "sic": 3571, "tickers": ["AAA"]},
               2: {"name": "Double B Corp", "sic": 2000, "tickers": ["BBB"]},
               3: {"name": "Cee Co", "sic": 1311, "tickers": ["CCC"]},
               4: {"name": "New Co", "sic": 7372, "tickers": ["NEW"]},
               5: {"name": "Gone Corp", "sic": 2000, "tickers": []}}
    return {"floats": floats, "income": pd.DataFrame({"cik": [1, 3], "year": [2009, 2009], "val": [1e9, -1e8]}),
            "headers": headers, "tickers": {1: "AAA", 2: "BBB", 3: "CCC", 4: "NEW"},
            "monthly": {"close": close, "adj": adj, "open": close.copy()},
            "irx": pd.Series(5.0, index=pd.bdate_range("2011-01-03", "2011-12-30"))}


def test_ticker_and_exclusion_rules():
    assert sw.common_ticker(["BRK-B", "BRK-A"]) == "BRK-B"
    assert sw.common_ticker(["JPM-PC", "JPM"]) == "JPM"
    assert sw.common_ticker([]) is None
    assert sw.excluded("Energy Transfer LP", 4922) and sw.excluded("SPDR GOLD TRUST", 6221)
    assert sw.excluded("Plains All American Pipeline, L.P.", 4610)
    assert not sw.excluded("Apple Inc.", 3571) and not sw.excluded("Blackstone Inc.", 6282)


def test_latest_float_uses_only_the_window():
    f = pd.DataFrame({"cik": [1, 1, 1, 1], "entityName": "A",
                      "end": pd.to_datetime(["2008-06-30", "2009-06-30", "2010-06-30", "2010-12-31"]),
                      "val": [1.0, 2.0, 3.0, 4.0]})
    assert sw.latest_float(f, 2010).at[1, "val"] == 3.0          # July 2008 - June 2010, the latest one


def test_universe_sizes_ranks_and_profit_rule():
    d = _data()
    u = sw.universe(d, 2010, top=3)
    assert list(u.ticker) == ["AAA", "BBB", "CCC"]                # NEW has no 2009 close; Gone Corp has no ticker
    assert np.isclose(u.loc[u.ticker == "AAA", "size"].iloc[0], 20e9)   # float x price change since the float date
    assert np.isclose(u.loc[u.ticker == "AAA", "ret"].iloc[0], 1.0)
    assert list(sw.universe(d, 2010, top=2).ticker) == ["AAA", "BBB"]
    assert list(sw.universe(d, 2010, top=3, profitable_only=True).ticker) == ["AAA", "BBB"]  # unknown = profitable
    assert sw.missing_count(d, 2010, top=5) == 1


def test_data_checks_rescale_wrong_floats_and_drop_splices():
    d = _data()
    # a year's trading: AAA $12B vs an estimated $20B, BBB $1B vs $15B (under 10%: a float tagged 1,000x too big),
    # CCC $12B vs $7.5B
    d["dollar_vol"] = pd.DataFrame({"AAA": 1e9, "BBB": 1e9 / 12, "CCC": 1e9}, index=ME)
    u = sw.universe(d, 2010, top=3)
    assert list(u.ticker) == ["AAA", "CCC", "BBB"]
    assert np.isclose(u.set_index("ticker").at["BBB", "size"], 15e6) and u.set_index("ticker").at["BBB", "rescaled"] == 1
    assert list(sw.universe(d, 2010, top=3, checks=False).ticker) == ["AAA", "BBB", "CCC"]
    d["dollar_vol"]["BBB"] = 1e9 / 12e3                         # 1,000,000x too big: divided twice
    assert np.isclose(sw.universe(d, 2010, top=3).set_index("ticker").at["BBB", "size"], 15e3)
    d["monthly"]["close"].loc["2010-06-30", "CCC"] = 1.0       # 15-fold since the float date: a spliced series
    assert list(sw.universe(d, 2010, top=3).ticker) == ["AAA", "BBB"]


def test_hold_return_buys_the_january_open():
    m = _data()["monthly"]
    # adjusted +20% over 2011, bought at 21 instead of the 20 close: 1.2 * 20 / 21 - 1
    assert np.isclose(sw.hold_return(m, "AAA", 2010), 1.2 * 20 / 21 - 1)
    assert np.isclose(sw.hold_return(m, "AAA", 2010, months=1), 0.0)
    assert np.isnan(sw.hold_return(m, "ZZZ", 2010))


def test_no_lookahead_in_the_pick():
    d = _data()
    before = sw.universe(d, 2010)
    d["monthly"] = {k: v.copy() for k, v in d["monthly"].items()}
    for k in d["monthly"]:
        d["monthly"][k].loc["2011-01-31":] *= np.linspace(0.1, 9.0, 4)
    d["floats"] = pd.concat([d["floats"], pd.DataFrame({"cik": [2], "entityName": ["Double B Corp"],
                                                        "end": [pd.Timestamp("2010-09-30")], "val": [1e15]})])
    pd.testing.assert_frame_equal(before, sw.universe(d, 2010))


def test_books_pick_and_costs():
    d = _data()
    b = sw.books(d, [2010], universes={2010: sw.universe(d, 2010)})
    assert b.at[2011, "pick"] == "AAA"
    assert np.isclose(b.at[2011, "top1"], 1.2 * 20 / 21 - 1 - 2 * sw.COST)
    assert np.isclose(b.at[2011, "rf"], 0.05)
    assert b.at[2011, "pick_pct"] == 1.0                          # the best of the four the next year too


def test_stats_and_pass_rule():
    idx = [2011, 2012, 2019, 2020]
    flat = pd.Series(0.1, index=idx)
    good = sw.stats(pd.Series([0.5, 0.3, 0.4, 0.6], index=idx), flat, flat, flat * 0)
    assert np.isclose(good["ex_ew"], 0.35) and good["ex_ew_t"] > 2
    assert sw.passes(good, spy_cagr=0.1)
    bad = sw.stats(pd.Series([0.9, 0.9, 0.0, 0.0], index=idx), flat, flat, flat * 0)
    assert bad["ex_ew_h2"] < 0 and not sw.passes(bad, spy_cagr=0.1)


def test_press_list_has_one_sourced_row_per_year():
    p = pd.read_csv(sw.PRESS)
    assert list(p.year) == list(range(sw.FIRST_RANK, sw.LAST_RANK + 1))
    assert p.ticker.notna().all() and p.url.str.startswith("http").all() and (p.reported_return > 0).all()


def test_gbp_path_converts_once_and_values_at_each_year_end():
    fx = pd.Series([1.50, 1.25, 1.20], index=pd.to_datetime(["2010-12-31", "2011-12-30", "2012-12-31"]))
    hold = pd.Series({2011: 0.10, 2012: np.nan})              # a missing year counts as 0% (cash)
    p = sw.gbp_path(hold, fx)
    assert list(p.index) == [2010, 2011, 2012]
    assert np.isclose(p[2010], 10_000)
    assert np.isclose(p[2011], 10_000 * 1.10 * 1.50 / 1.25)   # the dollar's rise adds to the pound value
    assert np.isclose(p[2012], 10_000 * 1.10 * 1.50 / 1.20)
    assert np.isclose(sw.worst_fall(pd.Series([100.0, 50.0, 120.0, 90.0])), -0.5)


def test_reported_hold_fills_only_missing_prices():
    (y, t), (v, src) = next(iter(sw.REPORTED_HOLDS.items()))
    assert (y, t) == (2011, "CTRA") and np.isclose(v, 249.96 / 190.32 - 1) and "10-K" in src
    d = _data()
    pb = sw.press_book(d)                                     # no CTRA prices in the synthetic data
    assert pb.loc[y + 1, "source"] == "10-K" and np.isclose(pb.loc[y + 1, "hold"], v - 2 * sw.COST)


def test_basket_path_matches_the_yearly_books_and_marks_months():
    d = _data()
    p = sw.basket_path(d, {2011: ["AAA"]})                    # bought at 21.0 (January open), adj 22.8 in December
    hold = sw.hold_return(d["monthly"], "AAA", 2010)
    assert np.isclose(p[pd.Timestamp("2010-12-31")], 10_000)
    assert np.isclose(p[pd.Timestamp("2011-12-31")], 10_000 * (1 + hold - 2 * sw.COST))   # = books()' year-end
    # March: adj 21.0 x 0.95 vs 20.0 x 0.95 at the end of 2010, bought at the 21.0 open after the 20.0 close -> flat,
    # less the buy's cost
    assert np.isclose(p[pd.Timestamp("2011-03-31")], 10_000 * (21.0 * 0.95 / (20.0 * 0.95) * 20.0 / 21.0) * (1 - sw.COST))
    two = sw.basket_path(d, {2011: ["AAA", "CCC", "MISSING"]})        # equal weight; a ticker without prices is skipped
    h2 = (hold + sw.hold_return(d["monthly"], "CCC", 2010)) / 2
    assert np.isclose(two[pd.Timestamp("2011-12-31")], 10_000 * (1 + h2 - 2 * sw.COST))
    held = sw.basket_path(d, {2011: ["AAA"]}, cost=0.0)              # a benchmark that is simply held: no costs
    assert np.isclose(held[pd.Timestamp("2011-12-31")], 10_000 * (1 + hold))
    rep = sw.basket_path(d, {2011: ["GONE"]}, reported={2011: 0.30})  # known only from a filing: flat, then the return
    assert np.isclose(rep[pd.Timestamp("2011-06-30")], 10_000 * (1 - sw.COST))
    assert np.isclose(rep[pd.Timestamp("2011-12-31")], 10_000 * (1.30 - 2 * sw.COST))
