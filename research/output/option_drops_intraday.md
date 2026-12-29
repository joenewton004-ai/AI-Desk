# Trading options after a sharp fall within the day, on minute bars (generated)

Options: the option_drops set (weekly options picked 4 weeks before expiry, 2/5/10% out of the money, on SPY, QQQ, NVDA, TSLA, AAPL, AMD, META, AMZN, PLTR, COIN, 2024-02-01 to 2026-12-28), with 1-minute Alpaca bars (trades; no quotes). Falls were found in 5,634 options. Baseline: 551,291 entries at fixed times (10:00am-3:00pm every 30 minutes) on 718 trading days.

DOWN 50% ON THE DAY = the first minute from 9:45am to 3pm when the option's minute VWAP was 50%+ below yesterday's closing price (3:30-4pm VWAP): 14,027 cases on 713 days (6,620 in the first half, 7,407 in the second); 77% have a baseline cell.

## The test (rules fixed before running)

Buy at the next minute's VWAP + $0.02, sell 60 minutes later at the first trade's VWAP - $0.02. Excess = vs the same options bought at fixed times on days without such a fall, in the same cell (stock, type, distance from the stock price, days left, time of day, half).

| Version | Cases | Buying: average (t) | Median | Made money | 1st / 2nd half | Excess vs baseline (t) | Excess 1st / 2nd half | Selling: average, 1st / 2nd half | Selling won | Buy passes? | Sell passes? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Down 50%+ on the day (main) | 14,027 | -10.3% (-9.8) | -13.3% | 29% | -11.8% / -9.0% | -6.1% (-10.7) | -5.2% / -7.0% | -13.3%: -11.9% / -14.7% | 44% | no | no |
| Check: 50%+ below its 60-minute high | 7,638 | -10.8% (-6.6) | -19.4% | 30% | -11.5% / -10.1% | -7.1% (-7.3) | -5.7% / -8.3% | -16.2%: -15.2% / -17.1% | 46% | no | no |
| Down 50%+ on the day, $0.05 a share costs | 14,027 | -21.4% (-22.1) | -21.9% | 22% | -22.9% / -19.9% | -8.6% (-15.2) | -7.9% / -9.2% | -40.0%: -38.8% / -41.0% | 31% | no | no |

Main result (as pre-registered): buy (bounce) fails; sell (keeps falling) fails. With the point-in-time baseline (below): buy fails; sell fails.

## The comparison group, two ways

As pre-registered, the baseline left out every entry on a day the option fell at any time - including entries made BEFORE the fall. That uses the rest of the day: it drops the comparison trades that were about to crash, so the baseline looks better than it was. The point-in-time baseline drops only entries made at or after that day's first fall minute (what was known at the entry). Rows before costs show the option's own price change.

| Hold | Costs | After the fall: average (median) | Pre-registered: excess (t) | 1st / 2nd half | Its baseline | Point in time: excess (t) | 1st / 2nd half | Its baseline |
|---|---|---|---|---|---|---|---|---|
| 15 minutes | none | -0.4% (-1.9%) | -1.2% (-4.2) | -1.1% / -1.3% | +0.3% | -0.1% (-0.3) | -0.3% / +0.1% | -0.1% |
| 30 minutes | none | -0.5% (-3.6%) | -2.4% (-5.3) | -2.3% / -2.6% | +0.5% | -0.2% (-0.4) | -0.6% / +0.2% | -0.1% |
| 60 minutes | none | -0.2% (-5.4%) | -3.8% (-6.3) | -2.7% / -4.8% | +0.8% | -0.2% (-0.4) | -0.1% / -0.4% | -0.1% |
| to the close (3:45-4pm) | none | +0.9% (-12.7%) | -4.9% (-2.9) | -4.6% / -5.1% | +1.6% | +1.0% (0.5) | -0.1% / +1.9% | -0.0% |
| 60 minutes | $0.02 | -10.3% (-13.3%) | -6.1% (-10.7) | -5.2% / -7.0% | -1.7% | -2.7% (-4.3) | -2.8% / -2.6% | -2.8% |
| 60 minutes | $0.05 | -21.4% (-21.9%) | -8.6% (-15.2) | -7.9% / -9.2% | -5.1% | -5.2% (-8.4) | -5.5% / -4.9% | -6.4% |

Baseline entries: 551,291; the pre-registered rule drops 130,755 of them, the point-in-time rule 103,633.

## Holding for other lengths (after $0.02 costs; point-in-time baseline)

| Hold | Buying after the fall (median) | Excess vs similar options (t) | Excess 1st / 2nd half | Selling | Similar options, buying |
|---|---|---|---|---|---|
| 15 minutes | -10.5% (-9.3%) | -2.5% (-9.0) | -3.0% / -2.1% | -13.0% | -2.7% |
| 30 minutes | -10.5% (-11.0%) | -2.6% (-5.9) | -3.2% / -2.1% | -13.1% | -2.7% |
| 60 minutes | -10.3% (-13.3%) | -2.7% (-4.3) | -2.8% / -2.6% | -13.3% | -2.8% |
| to the close (3:45-4pm) | -8.9% (-20.5%) | -1.5% (-0.9) | -2.9% / -0.3% | -14.7% | -2.7% |
| to the next morning (9:30-9:45am) | -7.9% (-34.7%) | -3.5% (-1.6) | -6.2% / -1.1% | -13.2% | -1.6% |

Selling after the fall for 60 minutes at different costs a share each way:

| Cost each way | Average per trade | One contract of each |
|---|---|---|
| $0.0000 | +0.3% | +1.4% |
| $0.0025 | -1.2% | +1.1% |
| $0.0050 | -2.7% | +0.7% |
| $0.0100 | -6.0% | +0.1% |
| $0.0150 | -9.6% | -0.5% |
| $0.0200 | -13.3% | -1.2% |

## What happened after the fall

- Price when bought: median $0.73; 23% under $0.25 (baseline median $2.68). Yesterday's closing price: median $1.81.
- Got back to yesterday's closing price later the same day: 9%.
- Doubled or more within 60 minutes: 1.7% after costs (2.4% before); selling averaged -7.5% without those. Before costs the option's own price averaged -0.2% over the 60 minutes, -6.1% without the ones that doubled. Up 10x or more (after costs): 5 cases.
- The stock by the time of the fall, vs yesterday's close, in the option's favour: median -2.0%. Over the 60 minutes after buying: average -0.04%, median -0.01%.
- When it happened: 71% before 11am, 12% after 1pm.

### By type

| Type | Cases | Share | Buying for 60 min | Excess vs similar options, point in time (t) | Selling | Back to yesterday's close that day |
|---|---|---|---|---|---|---|
| calls | 7,123 | 51% | -11.8% | -3.3% (-4.3) | -10.3% | 7% |
| puts | 6,904 | 49% | -8.7% | -2.0% (-1.8) | -16.4% | 10% |

### By trading days left

| Trading days left | Cases | Share | Buying for 60 min | Excess vs similar options, point in time (t) | Selling | Back to yesterday's close that day |
|---|---|---|---|---|---|---|
| expiry day | 1,390 | 10% | -17.0% | +2.4% (0.7) | -25.8% | 21% |
| 1-2 | 3,138 | 22% | -12.8% | -7.3% (-4.2) | -18.9% | 13% |
| 3-4 | 3,018 | 22% | -11.5% | -1.7% (-2.0) | -13.5% | 9% |
| 5-9 | 4,141 | 30% | -8.6% | -2.4% (-3.6) | -8.8% | 4% |
| 10+ | 2,340 | 17% | -4.3% | -0.1% (-0.1) | -6.3% | 3% |

### By time of the fall

| Time of the fall | Cases | Share | Buying for 60 min | Excess vs similar options, point in time (t) | Selling | Back to yesterday's close that day |
|---|---|---|---|---|---|---|
| before 11am | 10,024 | 71% | -11.5% | -2.9% (-3.3) | -15.0% | 10% |
| 11am-1pm | 2,354 | 17% | -7.4% | -2.2% (-3.9) | -9.7% | 6% |
| after 1pm | 1,649 | 12% | -6.8% | -2.3% (-1.3) | -8.8% | 3% |

### By distance out of the money when bought

| Distance out of the money when bought | Cases | Share | Buying for 60 min | Excess vs similar options, point in time (t) | Selling | Back to yesterday's close that day |
|---|---|---|---|---|---|---|
| in the money | 823 | 6% | -3.6% | -1.9% (-1.1) | +0.7% | 9% |
| 0-3% | 3,064 | 22% | -6.5% | -1.8% (-1.7) | -9.3% | 14% |
| 3-6% | 3,423 | 24% | -11.1% | -4.0% (-5.0) | -12.6% | 9% |
| 6-10% | 3,289 | 23% | -12.6% | -2.7% (-2.9) | -13.7% | 6% |
| 10-15% | 2,137 | 15% | -12.2% | -1.6% (-1.9) | -16.7% | 5% |
| 15%+ | 1,291 | 9% | -12.3% | -3.3% (-2.3) | -27.5% | 5% |

## The ten biggest 60-minute rebounds (hindsight - not a rule)

| Day | Option | Down by then | Time | Bought at | 60 minutes later | At the close |
|---|---|---|---|---|---|---|
| 2026-11-19 | AMD 465 put to 2026-11-20 | -89% | 9:45 | $0.16 | +4997% | +2729% |
| 2026-11-19 | AMD 490 put to 2026-11-20 | -86% | 9:45 | $0.67 | +2805% | +1828% |
| 2026-04-02 | AMD 212.5 call to 2026-04-02 | -97% | 9:45 | $0.06 | +2354% | +5865% |
| 2024-04-05 | TSLA 167.5 put to 2024-04-05 | -62% | 10:12 | $0.22 | +1983% | +855% |
| 2026-11-19 | AMD 507.5 put to 2026-11-20 | -79% | 9:45 | $1.79 | +1594% | +1228% |
| 2026-01-02 | META 660 put to 2026-01-02 | -54% | 10:00 | $1.25 | +886% | +578% |
| 2025-02-13 | AAPL 242.5 call to 2025-02-14 | -53% | 10:07 | $0.10 | +875% | +598% |
| 2025-09-05 | COIN 295 put to 2025-09-05 | -57% | 9:45 | $0.38 | +846% | -83% |
| 2026-10-09 | COIN 180 call to 2026-10-09 | -82% | 9:45 | $0.16 | +817% | +536% |
| 2026-05-27 | META 640 call to 2026-05-29 | -52% | 13:20 | $0.37 | +775% | +1799% |
