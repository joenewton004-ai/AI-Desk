# Trading options after a sharp fall in the option's price (generated)

Weekly options picked 4 weeks before expiry (2/5/10% out of the money, calls and puts) on SPY, QQQ, NVDA, TSLA, AAPL, AMD, META, AMZN, PLTR, COIN, 2024-02-01 to 2026-12-28, followed daily to expiry: 7,458 options, 64,540 option-days that pass the filters (VWAP the day before >= $0.20, 100+ contracts traded both days, 5+ trading days left). Prices = each day's VWAP (Alpaca trades; no quotes).

SHARP DECLINE = VWAP down 50%+ from the day before: 5,276 cases on 620 trading days (8.2% of option-days; 2,542 in the first half, 2,734 in the second).

## The test (rules fixed before running)

Buy at the next day's VWAP + $0.02, sell 3 trading days later at the VWAP - $0.02. Excess = vs other options of the same stock, type, distance from the stock price and days left, same half.

| Version | Cases | Buying: average return (t) | Median | Made money | 1st / 2nd half | Excess vs similar options (t) | Excess 1st / 2nd half | Selling: average return, 1st / 2nd half | Buy passes? | Sell passes? |
|---|---|---|---|---|---|---|---|---|---|---|
| Sharp decline (50%+ in a day) | 5,276 | -25% (-5.3) | -66% | 20% | -23% / -27% | -9% (-1.7) | -7% / -10% | -3%: -7% / +1% | no | no |
| Slide check (70%+ below the 5-day high) | 12,694 | -19% (-5.7) | -64% | 20% | -19% / -18% | -1% (-0.3) | -3% / +1% | -6%: -7% / -4% | no | no |
| Sharp decline, $0.05 a share costs | 5,276 | -34% (-7.7) | -75% | 18% | -33% / -35% | -10% (-2.1) | -9% / -11% | -33%: -45% / -22% | no | no |

Main result: buy (bounce) fails; sell (keeps falling) fails. All option-days in the baseline: buying for 3 days averaged -6%.

## Holding longer (descriptive)

| Hold | Buying after a sharp decline | Excess vs similar options (t) | Excess 1st / 2nd half | Selling: average, 1st / 2nd half | All other option-days, buying |
|---|---|---|---|---|---|
| 1 day | -20% (median -35%) | -6% (-2.9) | -7% / -5% | -10%: -11% / -8% | -6% |
| 3 days | -25% (median -66%) | -9% (-1.7) | -7% / -10% | -3%: -7% / +1% | -6% |
| 5 days | -24% (median -92%) | -3% (-0.3) | -10% / +3% | -3%: +9% / -14% | -8% |
| to expiry | -19% (median -100%) | +11% (0.7) | +1% / +20% | +1%: +14% / -11% | -13% |

Before costs, vs similar options (costs are a bigger slice of a cheap option, so part of the gap above is costs): 1 day -3.1% (t -1.5); 3 days -6.3% (t -1.2); 5 days +0.5% (t 0.0).

Bought at the last trade of the drop day instead (close + $0.02, same exit): average -21%, median -71%.

## Why buying and selling both lose

- Price after the fall: median $0.56; 30% under $0.25 and 10% under $0.10 (other option-days: median $3.01). $0.02 a share each way is a big slice of a cheap option.
- Before costs the price fell another 14% on average over 3 days (median -57%); other option-days -3%.
- Selling for 3 days won 72% of the time (median +42% of the premium) but averaged -3%: the 1.5% of cases that rebounded 5x or more wipe out the many small wins (without them, selling averaged +13%).
- One contract of each (weighting by price, so cheap options count less): buying -5.1%, selling -1.0%.

## What happened next

- Got back to the price of the day before the fall (VWAP) at some point before expiry: 16%.
- Expired worthless: 90%. Held to expiry from the next day: average -19%, median -100%.
- The stock over the 3 days after buying, in the option's favour: average +0.06%, median +0.04% (the move on the drop day itself: median -3.2%).

### By type

| Type | Cases | Share | Buying for 3 days | Excess vs similar options (t) | Back to the pre-fall price | Expired worthless |
|---|---|---|---|---|---|---|
| calls | 2,747 | 52% | -19% | -12% (-1.9) | 18% | 88% |
| puts | 2,529 | 48% | -32% | -5% (-0.6) | 14% | 91% |

### By cause

| Cause | Cases | Share | Buying for 3 days | Excess vs similar options (t) | Back to the pre-fall price | Expired worthless |
|---|---|---|---|---|---|---|
| earnings (volatility crush and/or the move) | 540 | 10% | -35% | -21% (-1.7) | 12% | 91% |
| implied volatility fell | 132 | 3% | -32% | -8% (-0.6) | 24% | 92% |
| price mismatch (unexplained) | 7 | 0% | +30% | +40% (1.9) | 71% | 0% |
| the stock moved against it | 4,483 | 85% | -23% | -8% (-1.4) | 16% | 90% |
| time decay | 114 | 2% | -31% | +8% (0.4) | 19% | 95% |

### By distance out of the money on the drop day

| Distance out of the money on the drop day | Cases | Share | Buying for 3 days | Excess vs similar options (t) | Back to the pre-fall price | Expired worthless |
|---|---|---|---|---|---|---|
| in the money | 40 | 1% | -15% | -13% (-1.2) | 30% | 50% |
| 0-3% | 320 | 6% | -13% | -0% (-0.0) | 28% | 71% |
| 3-6% | 974 | 18% | -22% | -8% (-1.4) | 19% | 85% |
| 6-10% | 1,479 | 28% | -19% | -5% (-0.7) | 17% | 89% |
| 10-15% | 1,313 | 25% | -27% | -9% (-1.2) | 14% | 94% |
| 15%+ | 1,150 | 22% | -36% | -18% (-2.1) | 11% | 97% |

### By trading days left

| Trading days left | Cases | Share | Buying for 3 days | Excess vs similar options (t) | Back to the pre-fall price | Expired worthless |
|---|---|---|---|---|---|---|
| 5-7 | 2,249 | 43% | -40% | -12% (-1.7) | 11% | 92% |
| 8-11 | 1,774 | 34% | -20% | -11% (-1.9) | 19% | 88% |
| 12-15 | 831 | 16% | -3% | -1% (-0.1) | 21% | 88% |
| 16+ | 422 | 8% | -11% | +1% (0.2) | 20% | 90% |

Where the fall came from (Black-Scholes split, 5,269 cases where both days' prices fit the model): the stock's move 85%, implied volatility 6%, one day of time decay 10%. Implied volatility the day before vs the drop day (median): 42% -> 43%.

## The ten biggest rebounds (hindsight - not a rule)

| Drop day | Option | Fell | Bought at | 3 days later | To expiry | Cause |
|---|---|---|---|---|---|---|
| 2026-04-02 | META 625 call to 2026-04-10 | -72% | $0.29 | +2906% | +1479% | the stock moved against it |
| 2025-01-22 | NVDA 130 put to 2025-01-31 | -70% | $0.20 | +2798% | +4329% | the stock moved against it |
| 2026-04-02 | AMZN 227.5 call to 2026-04-10 | -59% | $0.04 | +2664% | +17580% | the stock moved against it |
| 2025-06-12 | COIN 277.5 call to 2025-06-20 | -64% | $0.37 | +2646% | +7807% | the stock moved against it |
| 2025-06-12 | COIN 290 call to 2025-06-20 | -64% | $0.22 | +2359% | +7515% | the stock moved against it |
| 2025-01-22 | NVDA 137 put to 2025-01-31 | -71% | $0.68 | +2243% | +2318% | the stock moved against it |
| 2025-01-22 | NVDA 129 put to 2025-02-07 | -59% | $0.39 | +1928% | -100% | the stock moved against it |
| 2026-11-05 | AMD 555 call to 2026-11-13 | -86% | $0.71 | +1716% | -100% | the stock moved against it |
| 2025-08-01 | AAPL 215 call to 2025-08-08 | -66% | $0.27 | +1409% | +4776% | earnings (volatility crush and/or the move) |
| 2025-01-22 | NVDA 133 put to 2025-02-07 | -63% | $0.67 | +1302% | +357% | the stock moved against it |
