# Selling SPY options every month

_29 December 2026. Code: `research/options_selling.py`. Tables: `research/output/options_selling.md`.
Tests: `tests/test_options_selling.py`._

## The question
Option buyers pay for insurance, so option sellers should collect a premium over time. Does selling SPY
options every month beat simply holding SPY, after costs?

## Rules (fixed before running)
- Each month, the trading day after the third-Friday expiry, sell options expiring on the next third Friday
  (about 4 weeks), held to expiry. Spare cash earns T-bills.
- P100: sell an at-the-money put, fully cash-secured. P95: the same, 5% below the price.
- CC100 / CC102: own SPY and sell a call at the price / 2% above it (covered calls).
- SPREAD: sell the 5%-below put, buy the 10%-below put; 2 spreads per strike of cash (max loss 10% a month).
- Costs per option leg: 2% (low) or 6% (high) of its premium, plus $0.01 a share; paid again at expiry if it
  ends in the money.
- PASS = a higher Sharpe (above T-bills) than SPY in BOTH 1996-2010 and 2011-2026 at high costs.

## Option prices
Alpaca has real SPY option prices only from February 2024. For 1996-2026 each option is priced with
Black-Scholes using the VIX, scaled by how real options compared with the VIX in 2024-26 (implied vol / VIX:
at-the-money put 0.81, 5%-below put 1.11, 10%-below put 1.40, at-the-money call 0.87, 2%-above call 0.76).
Before 2024 those ratios are assumed; that is the main weakness. The 2024-26 re-run on real prices matches
the simulation closely (e.g. CC100 9.4%/yr real vs 9.1% simulated).

## Results (1996-2026, high costs)
| | Return/yr | Sharpe | Worst drop | 2008 |
|---|---|---|---|---|
| SPY | 9.6% | 0.50 | -50% | -40% |
| P100 at-the-money put | 3.0% | 0.14 | -44% | -32% |
| P95 5%-below put | 4.6% | 0.36 | -28% | -17% |
| CC100 at-the-money call | 4.5% | 0.27 | -39% | -27% |
| CC102 2%-above call | 6.3% | 0.38 | -42% | -30% |
| SPREAD | 0.7% | -0.13 | -41% | -25% |

None passes. P95 beat SPY in 1996-2010 (0.40 vs 0.29) but not after (0.32 vs 0.71). At low costs the best
are P95/CC100/CC102 at about 0.44-0.45, still below SPY's 0.50.

## What it means
- The insurance premium is real: the VIX was above SPY's next-month volatility 82% of the time, by 3.6
  points on average, and the sellers win 71-92% of months.
- But selling caps the upside and keeps most of the downside. The losses arrive in crashes (worst months
  -23% to -27%), so the premium is mostly payment for taking crash risk, not free money.
- 5%-below puts are the best risk control: about half SPY's worst drop and 17% in 2008, for 5 points a year
  less return. That is the same trade-off as the 200-day line.
- Put spreads lose: the protective put costs more than the extra premium earned.
- Only pricing every option at the raw VIX makes the 2%-above covered call pass (Sharpe 0.79), and that
  overprices those calls by about 30% compared with real 2024-26 prices - not believable.

## Caveats
SPY options are American (early assignment ignored); month-end marks only; real prices are last trades,
not bid/ask quotes; 2024-26 is just 29 usable months. Published indexes (Cboe PUT, BXM) report similar or
slightly better Sharpe than the S&P with lower volatility; verify against them if the site becomes reachable.
