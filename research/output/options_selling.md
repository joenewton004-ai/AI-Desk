# Selling SPY options monthly - generated tables

Cycles: 371 (1996-01 to 2026-12-18). Prices to 2026-12-28.

## 1. Real option prices vs the VIX (Alpaca, 2024-2026)

| Option | Months | Median implied vol / VIX | Middle half | Median volume |
|---|---|---|---|---|
| call1.00 | 34 | 0.87 | 0.84-0.89 | 2155 |
| call1.02 | 34 | 0.76 | 0.73-0.79 | 965 |
| put0.90 | 31 | 1.40 | 1.38-1.50 | 351 |
| put0.95 | 32 | 1.11 | 1.08-1.14 | 2431 |
| put1.00 | 34 | 0.81 | 0.78-0.87 | 1806 |

VIX minus the next month's actual SPY volatility, 1996-2026: average +3.6 points, positive 82% of days (the insurance premium sellers collect).

## 2. Simulated 1996-2026 (VIX-based prices, calibrated)

### Costs: low (2% of premium per leg)

| Strategy | Return/yr | Sharpe | Sharpe 1996-2010 | Sharpe 2011-2026 | Worst drop | Worst month | 2008 | 2020 | 2022 | Beats T-bills |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | +9.6% | 0.50 | 0.29 | 0.71 | -50% | -28.6% | -40% | +21% | -10% | 64% |
| P100 | +4.6% | 0.28 | 0.19 | 0.38 | -41% | -27.4% | -29% | -7% | -8% | 77% |
| P95 | +5.2% | 0.44 | 0.50 | 0.39 | -26% | -23.4% | -15% | -8% | +5% | 92% |
| CC100 | +6.5% | 0.44 | 0.35 | 0.54 | -38% | -26.4% | -26% | -4% | -5% | 78% |
| CC102 | +7.3% | 0.45 | 0.29 | 0.62 | -41% | -27.5% | -29% | -0% | -9% | 71% |
| SPREAD | +2.4% | 0.08 | -0.03 | 0.22 | -32% | -10.7% | -18% | -2% | -7% | 92% |

### Costs: high (6% of premium per leg)

| Strategy | Return/yr | Sharpe | Sharpe 1996-2010 | Sharpe 2011-2026 | Worst drop | Worst month | 2008 | 2020 | 2022 | Beats T-bills |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | +9.6% | 0.50 | 0.29 | 0.71 | -50% | -28.6% | -40% | +21% | -10% | 64% |
| P100 | +3.0% | 0.14 | 0.05 | 0.24 | -44% | -28.7% | -32% | -10% | -10% | 76% |
| P95 | +4.6% | 0.36 | 0.40 | 0.32 | -28% | -24.4% | -17% | -10% | +4% | 92% |
| CC100 | +4.5% | 0.27 | 0.19 | 0.36 | -39% | -26.5% | -27% | -8% | -8% | 78% |
| CC102 | +6.3% | 0.38 | 0.22 | 0.55 | -42% | -27.5% | -30% | -2% | -10% | 71% |
| SPREAD | +0.7% | -0.13 | -0.25 | 0.02 | -41% | -14.3% | -25% | -9% | -10% | 92% |

### Sensitivity: every option priced at the raw VIX (generous to at-the-money sellers), high costs

| Strategy | Return/yr | Sharpe | Sharpe 1996-2010 | Sharpe 2011-2026 | Worst drop | Pass |
|---|---|---|---|---|---|---|
| SPY | +9.6% | 0.50 | 0.29 | 0.71 | -50% | - |
| P100 | +7.9% | 0.53 | 0.45 | 0.62 | -39% | fail |
| P95 | +2.7% | 0.13 | 0.14 | 0.11 | -30% | fail |
| CC100 | +7.9% | 0.56 | 0.48 | 0.64 | -37% | fail |
| CC102 | +12.1% | 0.79 | 0.65 | 0.93 | -37% | PASS |
| SPREAD | +4.1% | 0.29 | 0.27 | 0.32 | -30% | fail |

PASS rule (fixed in advance): Sharpe above SPY's in both halves at high costs.

| Strategy | Pass |
|---|---|
| P100 | fail |
| P95 | fail |
| CC100 | fail |
| CC102 | fail |
| SPREAD | fail |

## 3. Real Alpaca prices, 2024-2026 (same trades, low costs)

Months with every leg traded: 29.

| Strategy | Real: return/yr | Real: Sharpe | Real: worst month | Simulated, same months: return/yr | Simulated: Sharpe |
|---|---|---|---|---|---|
| SPY | +11.3% | 0.52 | -10.0% | +11.3% | 0.52 |
| P100 | +8.5% | 0.53 | -8.4% | +8.0% | 0.49 |
| P95 | +5.5% | 0.42 | -4.2% | +5.7% | 0.47 |
| CC100 | +9.4% | 0.64 | -8.1% | +9.1% | 0.61 |
| CC102 | +9.3% | 0.53 | -9.2% | +9.1% | 0.51 |
| SPREAD | +2.7% | -0.11 | -9.3% | +2.8% | -0.10 |
