# What makes options spike - generated tables

8,802 real weekly contracts bought at the close of the previous expiry, 2024-02-09 to 2026-12-28; 10 names.

## 1. Buying every contract (held to expiry)

| Side | Out of the money | Contracts | Average return | After $0.02 spread | Median | Expire worthless | 5x+ at expiry | 10x+ at expiry | Touched 10x | Sell at 10x if touched | Sell at 3x if touched |
|---|---|---|---|---|---|---|---|---|---|---|---|
| call | 2% | 1488 | +25% | +24% | -100% | 65% | 7.9% | 1.8% | 2.8% | +18% | +6% |
| call | 5% | 1478 | +23% | +17% | -100% | 81% | 7.7% | 3.5% | 6.0% | +4% | -4% |
| call | 10% | 1380 | -6% | -13% | -100% | 93% | 4.4% | 3.0% | 6.0% | -30% | -27% |
| put | 2% | 1502 | -14% | -15% | -100% | 71% | 5.5% | 0.8% | 1.3% | -14% | -14% |
| put | 5% | 1485 | -24% | -25% | -100% | 86% | 5.3% | 2.5% | 4.3% | -27% | -28% |
| put | 10% | 1469 | -50% | -53% | -100% | 95% | 2.9% | 1.9% | 3.4% | -61% | -54% |
| all | all | 8802 | -8% | -11% | -100% | 82% | 5.6% | 2.2% | 4.0% | -18% | -20% |

## 2. By name (all sides and strikes)

| Name | Contracts | Average return | 10x+ at expiry | Touched 10x | Earnings weeks |
|---|---|---|---|---|---|
| AAPL | 897 | -24% | 2.3% | 4.6% | 7% |
| AMD | 892 | +28% | 3.0% | 4.9% | 7% |
| AMZN | 897 | -24% | 1.4% | 2.8% | 7% |
| COIN | 893 | +24% | 3.2% | 5.0% | 8% |
| META | 874 | -8% | 2.7% | 4.7% | 7% |
| NVDA | 892 | -9% | 1.9% | 4.1% | 8% |
| PLTR | 898 | +15% | 2.3% | 4.6% | 7% |
| QQQ | 838 | -24% | 1.9% | 2.9% | 0% |
| SPY | 818 | -57% | 1.0% | 2.0% | 0% |
| TSLA | 903 | -2% | 2.3% | 3.8% | 12% |

## 3. By entry price (the cheap 'lottery tickets')

| Price paid per share | Contracts | Average return | After $0.02 spread | Expire worthless | 10x+ at expiry | Touched 10x |
|---|---|---|---|---|---|---|
| under $0.10 | 1183 | -71% | -80% | 99% | 0.2% | 2.0% |
| $0.10-0.25 | 896 | -19% | -27% | 95% | 2.3% | 4.0% |
| $0.25-1 | 2028 | -0% | -4% | 88% | 3.9% | 6.2% |
| $1-3 | 2597 | +10% | +9% | 76% | 2.7% | 4.4% |
| over $3 | 2098 | +4% | +4% | 66% | 1.2% | 2.4% |

## 4. What the 10x+ winners had in common

| | 10x+ at expiry | All other contracts |
|---|---|---|
| Contracts | 197 | 8605 |
| Earnings release inside the week | 4% | 7% |
| Median price paid | $0.97 | $1.18 |
| Median stock move (in the option's direction) | +13.6% | -0.1% |
| Median move vs what the price expected (z, standard deviations) | 2.3 | 0.6 |
| 5-10% out of the money | 80% | 66% |
| Calls | 61% | 49% |

Weekly stock moves vs the move priced in (2%-out-of-the-money call's implied volatility, 1488 name-weeks):
beyond 2 standard deviations 7.0% (a bell curve says 4.6%), beyond 3 1.1% (bell curve 0.3%). Earnings weeks: beyond 2 = 6.2%; other weeks 7.0%.

## 5. The 25 biggest winners at expiry

| Contract | Bought | Paid | Worth at expiry | Multiple | Stock move | Moved (sd) | Earnings week | Contracts traded that day |
|---|---|---|---|---|---|---|---|---|
| QQQ 2026-04-17 642 call | 2026-04-10 | $0.04 | $6.85 | 171x | +6.2% | +2.9 | no | 268 |
| AMZN 2026-04-10 230 call | 2026-04-02 | $0.05 | $8.38 | 168x | +13.6% | +3.0 | no | 298 |
| AMD 2025-10-10 180 call | 2025-10-03 | $0.49 | $34.90 | 71x | +30.5% | +4.0 | no | 15,459 |
| SPY 2026-08-07 762 call | 2026-07-31 | $0.16 | $11.26 | 70x | +3.5% | +3.1 | no | 2,414 |
| AAPL 2025-08-08 222.5 call | 2025-08-01 | $0.12 | $6.85 | 57x | +13.3% | +2.5 | no | 13,538 |
| COIN 2025-06-20 267.5 call | 2025-06-13 | $0.82 | $40.88 | 50x | +27.1% | +3.3 | no | 6,014 |
| AMD 2024-07-19 162.5 put | 2024-07-12 | $0.23 | $10.92 | 47x | -16.5% | -2.7 | no | 720 |
| AMZN 2026-04-10 220 call | 2026-04-02 | $0.42 | $18.38 | 44x | +13.6% | +3.4 | no | 4,787 |
| NVDA 2025-05-16 128 call | 2025-05-09 | $0.17 | $7.40 | 44x | +16.1% | +2.6 | no | 22,979 |
| TSLA 2024-03-08 182.5 put | 2024-03-01 | $0.17 | $7.16 | 42x | -13.5% | -2.4 | no | 4,821 |
| AMD 2026-04-24 305 call | 2026-04-17 | $1.07 | $42.81 | 40x | +24.9% | +3.1 | no | 1,026 |
| NVDA 2025-01-31 128 put | 2025-01-24 | $0.20 | $7.93 | 40x | -15.8% | -2.6 | no | 3,167 |
| AAPL 2025-04-04 195 put | 2025-03-28 | $0.17 | $6.62 | 39x | -13.5% | -2.4 | no | 720 |
| SPY 2026-11-20 717 put | 2026-11-13 | $0.72 | $27.19 | 38x | -8.6% | -2.6 | no | 362 |
| TSLA 2024-11-08 275 call | 2024-11-01 | $1.24 | $46.22 | 37x | +29.0% | +3.1 | no | 9,391 |
| SPY 2025-04-04 528 put | 2025-03-28 | $0.62 | $22.72 | 37x | -9.1% | -2.7 | no | 1,310 |
| TSLA 2026-04-17 385 call | 2026-04-10 | $0.45 | $15.62 | 35x | +14.8% | +2.3 | no | 1,594 |
| META 2026-07-10 640 call | 2026-07-02 | $0.85 | $29.21 | 34x | +14.8% | +2.4 | no | 792 |
| COIN 2025-05-16 220 call | 2025-05-09 | $1.37 | $46.46 | 34x | +33.7% | +3.2 | no | 15,356 |
| PLTR 2026-05-29 150 call | 2026-05-22 | $0.20 | $6.54 | 33x | +14.4% | +2.3 | no | 4,019 |
| AMD 2025-04-04 93 put | 2025-03-28 | $0.24 | $7.24 | 30x | -16.9% | -2.5 | no | 545 |
| AAPL 2025-08-08 212.5 call | 2025-08-01 | $0.57 | $16.85 | 30x | +13.3% | +2.9 | no | 19,481 |
| AMZN 2026-01-09 237.5 call | 2026-01-02 | $0.34 | $9.88 | 29x | +9.2% | +2.5 | no | 14,437 |
| AMD 2025-10-10 172.5 call | 2025-10-03 | $1.47 | $42.40 | 29x | +30.5% | +4.2 | no | 12,331 |
| AAPL 2024-07-05 220 call | 2024-06-28 | $0.22 | $6.34 | 29x | +7.5% | +2.4 | no | 40,309 |

## 6. The 10 biggest spikes at their best price during the week (hindsight top)

| Contract | Paid | Best trade | Multiple at best | Worth at expiry | Earnings week |
|---|---|---|---|---|---|
| AMZN 2026-04-10 230 call | $0.05 | $10.60 | 212x | $8.38 | no |
| QQQ 2026-04-17 642 call | $0.04 | $8.01 | 200x | $6.85 | no |
| AMD 2025-10-10 180 call | $0.49 | $59.00 | 120x | $34.90 | no |
| SPY 2026-08-07 762 call | $0.16 | $15.57 | 97x | $11.26 | no |
| SPY 2026-08-07 784 call | $0.01 | $0.85 | 85x | $0.00 | no |
| AAPL 2025-08-08 222.5 call | $0.12 | $8.50 | 71x | $6.85 | no |
| META 2026-07-02 605 call | $0.36 | $25.00 | 69x | $0.00 | no |
| NVDA 2025-01-31 128 put | $0.20 | $12.42 | 62x | $7.93 | no |
| TSLA 2024-03-08 182.5 put | $0.17 | $9.35 | 55x | $7.16 | no |
| NVDA 2024-03-08 905 call | $1.28 | $68.23 | 53x | $0.00 | no |
