# Trading options after a sharp fall within the day (minute bars)

_December 2026. Code: `research/option_drops_intraday.py`. Full tables: `research/output/option_drops_intraday.md`.
Follows `OPTION_DROPS.md`, which tested falls from one day to the next._

## The question

When an option is down 50% or more on the day, does it bounce back within the hour (buy it), or keep sliding (sell it)?

## The data

- **Options:** the same 8,921 weekly options as `OPTION_DROPS.md` (10 names, picked four weeks before expiry, 2%, 5% or
  10% out of the money, February 2024 to December 2026).
- **Prices:** every 1-minute bar of their lives, from Alpaca's real trades (14.8 million bars), plus 1-minute stock
  prices. Alpaca keeps no history of bid and ask prices.

## The test (fixed before running)

- **Down 50% on the day:** the first minute between 9:45am and 3pm when the option's price (that minute's average
  trade price) was half or less of yesterday's closing price. Yesterday's closing price is the average of its trades
  from 3:30 to 4pm. There were 14,027 cases, on 713 days. To count, the option had to:
  - close at $0.20 or more yesterday;
  - trade 100+ contracts yesterday, and 20+ today up to that minute.
- **The trade:** buy at the next minute's price plus $0.02 a share, sell an hour later minus $0.02.
- **The comparison:** the same options bought at fixed times (10:00am, 10:30am, ... 3pm), matched on stock, call or
  put, distance from the stock price, days left and time of day.
- **To pass:** the same rules as the daily study.
  - Bounce: beat similar options with t of at least 2, in both halves, and make money after costs in both halves.
  - Keeps falling: the reverse, and selling must make money in both halves.

## One fix after the first run

As written before the run, the comparison group left out every day on which the option crashed at any time. That
included comparison trades made *before* the crash, such as a 10am entry on a day the option fell apart at noon.
That's hindsight: it threw out exactly the comparison trades that were about to lose, so similar options looked about
4% better than they really were. The first run showed what looked like a strong slide (-3.8% vs similar options before
costs, t -6.3), and that slide came entirely from this. The fixed comparison keeps those entries and drops only
entries made after that day's crash. The report shows both. The verdict is the same either way.

## Results: neither passes

| | Buying for an hour | Typical (median) | Made money | Selling for an hour | Passes? |
|---|---|---|---|---|---|
| Down 50%+ on the day | **-10%** (both halves: -12%, -9%) | -13% | 29% | -13% (-12%, -15%) | no, either way |
| Check: 50%+ below its high of the past hour | -11% | -19% | 30% | -16% | no |
| Down 50%+, $0.05 a share costs | -21% | -22% | 22% | -40% | no |

Compared with similar options (fixed comparison):

| Hold | Before costs: crashed option vs similar (t) | After $0.02 costs (t) |
|---|---|---|
| 15 minutes | -0.1% (-0.3) | -2.5% (-9.0) |
| 1 hour | -0.2% (-0.4) | -2.7% (-4.3) |
| To the close | +1.0% (0.5) | -1.5% (-0.9) |

## What this shows

- **Before costs, an option that just crashed behaves like any other option.** Over the next 15 minutes, hour or rest of
  the day, it did the same as similar options at ordinary times. There's no bounce and no follow-through.
- **After costs it does about 3% worse, only because it's cheap.** The typical crashed option cost $0.73, against $2.68
  for similar options at ordinary times, so the same $0.02 a share takes a much bigger slice.
- **Buying the dip within the day loses.**
  - An hour later the option was down another 10% on average.
  - Only 29% made money, and only 9% got back to yesterday's closing price that day.
- **Selling doesn't pay either.**
  - Before costs, the option's own price went nowhere over the hour on average (-0.2%). The typical one slipped 5%,
    but the 2% that doubled made up for the rest; without them the average was -6%.
  - So a seller has nothing to collect. Averaged per trade, selling lost money even at a quarter of a cent a share.
    Counting one contract per trade, it broke even at about 1 cent a share each way. At $0.02 it lost 13%.
    Real costs for options this cheap are usually higher.
- **The stock had already done its damage.** By the time of the crash the stock had moved 2% against the option
  (median). Over the next hour it barely moved (-0.01%).
- **Most crashes come early.** 71% happened before 11am.
- **The biggest rebounds were real reversals, and very rare.** Only 5 of 14,027 rose 10-fold or more within the hour.
  - **AMD, 19 November 2026:** AMD was up 3% at 9:45am, then fell 11% in the next hour (549 to 487). Puts expiring the
    next day had crashed 86-89% by 9:45; within the hour they were worth 29-51 times what they cost.
  - **AMD, 2 April 2026:** AMD went from 201.7 at 9:45am to 213.2 by 10:45am. A call bought for $0.06 on its expiry
    day, after a 97% fall, was worth about 25 times as much an hour later.

## Caveats

- **Trade prices, not fills.** There's no bid and ask history, so costs are a flat $0.02 a share (also $0.05). A
  minute's average price is optimistic in a fast market.
- **Hindsight names.** These are 10 popular stocks chosen today, over about 3 mostly rising years.
- **Not every option.** Each option was picked 4 weeks out at three strikes. SPY and QQQ options that expire every day
  (most "0DTE" trading) are only in the test on this set's Fridays.
- **One trade per option per day,** at the first time it was down 50%.
- **The breakdowns** (calls vs puts, days left, time of day, distance from the stock price) are in the full report.
  They're many small slices of one test, so treat any standout as chance.

## Verdict

There's no edge either way. An option that's down 50% on the day is just a cheap option: before costs it moves like
any similar option, and after costs both buying (-10% an hour) and selling (-13%) lose. Research-only
(`option_drops_intraday` in the register).
