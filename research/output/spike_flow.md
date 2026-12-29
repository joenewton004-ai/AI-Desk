# Short selling, dark pools and whale option trades before big option weeks (generated)

Same 1507 name-weeks as research/output/spike_causes.md (2024-02-01 to 2026-12-28; SPY, QQQ, NVDA, TSLA, AAPL, AMD, META, AMZN, PLTR, COIN). Free data: FINRA short interest, daily short volume, weekly dark-pool volume; Alpaca's raw daily volume and every option trade on the entry day in the six contracts bought (2/5/10% calls and puts). Each value is used only once public at the entry close. A BIG SURPRISE = |z| > 2 (6.2% of weeks).

## Data coverage

| Measure input | Weeks with a value | Median | 10th - 90th percentile |
|---|---|---|---|
| days to cover | 1507 | 1.49 | 1.00 - 2.62 |
| short interest change | 1507 | -0.3% | -11.1% - 12.1% |
| short share of off-exchange volume | 1507 | 47.8% | 35.9% - 59.7% |
| off-exchange share of all volume | 1507 | 40.6% | 29.9% - 53.3% |
| dark-pool share of all volume | 1507 | 13.0% | 7.6% - 19.0% |
| SPY 5-day / 60-day volume | 1507 | 0.95 | 0.73 - 1.26 |
| $25,000+ premium on the entry day | 1507 | $476,960 | $15,000 - $4,675,795 |
| sweep share of contracts traded | 1507 | 3.3% | 0.9% - 7.8% |

Weeks with at least one $25,000+ trade in the six contracts: 1356 of 1507. Entry-day option trades read: 9,998,267.

## Could these have flagged the big weeks?

Rules fixed before running (docstring): (a) more big surprises in flagged weeks with t >= 2 (clustered by week), (b) more in both halves, (c) the ticket (5% strangle, or the 5% call/put the measure points to) makes money after $0.02 a share per leg in both halves.

| Measure | Flags when | Weeks flagged | Big surprises: flagged vs rest | t | 1st half | 2nd half | Ticket return flagged (rest) | 1st / 2nd half | Without its best ticket | Passes? |
|---|---|---|---|---|---|---|---|---|---|---|
| heavily_shorted | days to cover (shares short / average daily volume) in its top 20% | 449 of 1307 (34%) | 6.5% vs 6.6% | -0.1 | 4.8% vs 8.6% | 7.3% vs 5.1% | -10% (+4%) | -30% / -0% | -18% | no |
| shorts_adding_or_covering | short interest up most since the last report -> put; down most -> call | 543 of 1307 (42%) | 7.2% vs 6.2% | 0.8 | 8.1% vs 7.1% | 6.4% vs 5.6% | +7% (-17%) | +29% / -12% | -0% | no |
| short_volume_tilt | most of the off-exchange volume sold short (5 days) -> put; least -> call | 580 of 1307 (44%) | 7.4% vs 5.9% | 1.2 | 8.5% vs 6.7% | 6.6% vs 5.5% | +12% (-29%) | +13% / +10% | +4% | no |
| off_exchange_heavy | unusually much of the stock trading off-exchange (5 days, top 20%) | 191 of 1307 (15%) | 7.9% vs 6.4% | 0.6 | 7.5% vs 7.6% | 8.1% vs 5.5% | +16% (-4%) | +42% / -4% | +0% | no |
| dark_pool_heavy | unusually much trading in dark pools (latest published week, top 20%) | 693 of 1307 (53%) | 7.4% vs 5.7% | 1.1 | 9.3% vs 6.0% | 6.3% vs 5.4% | +5% (-8%) | +30% / -8% | +3% | no |
| market_volume_surge | the whole market (SPY) trading far more than usual (5 vs 60 days, top 20%) | 360 of 1307 (28%) | 3.3% vs 7.8% | -2.6 | 2.2% vs 10.3% | 4.4% vs 6.4% | -25% (+8%) | -34% / -18% | -29% | no |
| whale_trades | $25,000+ trades in these options on the entry day: premium in its top 20% | 275 of 1307 (21%) | 5.8% vs 6.8% | -0.6 | 7.1% vs 7.7% | 4.4% vs 6.2% | +13% (-5%) | +47% / -22% | +3% | no |
| sweeps | share of these options bought or sold as intermarket sweeps, top 20% | 190 of 1307 (15%) | 7.4% vs 6.4% | 0.5 | 10.7% vs 6.7% | 2.6% vs 6.3% | +16% (-4%) | +72% / -69% | +1% | no |
| whale_calls_or_puts | the $25,000+ trades mostly in calls -> call; mostly in puts -> put | 417 of 1156 (36%) | 7.0% vs 6.5% | 0.3 | 5.4% vs 9.0% | 8.0% vs 4.9% | -9% (-17%) | -2% / -14% | -18% | no |
| whale_buying_tilt | whales net buying calls (tick test) -> call; net buying puts -> put | 449 of 1156 (39%) | 7.6% vs 6.1% | 1.0 | 8.4% vs 7.3% | 7.1% vs 5.3% | +12% (-11%) | +42% / -6% | +3% | no |

- shorts_adding_or_covering: big surprises the way it pointed 3.7% of flagged weeks, the other way 3.5%.
- short_volume_tilt: big surprises the way it pointed 4.1% of flagged weeks, the other way 3.3%.
- whale_calls_or_puts: big surprises the way it pointed 3.4% of flagged weeks, the other way 3.6%.
- whale_buying_tilt: big surprises the way it pointed 3.8% of flagged weeks, the other way 3.8%.

Post-hoc check (added after the table above, not part of the pass rule): did the directional measures pick better tickets than average? Excess = the picked 5% call or put minus the average 5% call or put that half; t clustered by week.

| Measure | Calls it picked | All calls | Puts it picked | All puts | Excess per ticket | t |
|---|---|---|---|---|---|---|
| shorts_adding_or_covering | +30% | +24% | -13% | -22% | +7% | 0.3 |
| short_volume_tilt | +38% | +24% | -13% | -22% | +11% | 0.6 |
| whale_calls_or_puts | +47% | +30% | -33% | -16% | -7% | -0.4 |
| whale_buying_tilt | +48% | +30% | -22% | -16% | +6% | 0.4 |

Medians by year (series that trend make 'top 20% of its own past' flag more than 20% of weeks):

| Year | Dark-pool share | Days to cover | Off-exchange share | Sweep share |
|---|---|---|---|---|
| 2024 | 9.8% | 1.43 | 40.6% | 4.4% |
| 2025 | 12.7% | 1.25 | 41.0% | 3.4% |
| 2026 | 15.5% | 1.87 | 40.2% | 2.0% |

How often each measure was 'on' before the moves (descriptive - looking only at winners is hindsight):

| Measure | All weeks | Big-surprise weeks | 10x weeks |
|---|---|---|---|
| heavily_shorted | 34% | 34% | 31% (of 118) |
| shorts_adding_or_covering | 42% | 45% | 43% (of 118) |
| short_volume_tilt | 44% | 50% | 49% (of 118) |
| off_exchange_heavy | 15% | 17% | 15% (of 118) |
| dark_pool_heavy | 53% | 59% | 55% (of 118) |
| market_volume_surge | 28% | 14% | 19% (of 118) |
| whale_trades | 21% | 19% | 19% (of 118) |
| sweeps | 15% | 16% | 20% (of 118) |
| whale_calls_or_puts | 36% | 38% | 37% (of 107) |
| whale_buying_tilt | 39% | 44% | 44% (of 107) |

The 12 biggest winners: where each measure stood at the entry close (percentile of that name's own past weeks; '-' = not enough history):

| Week to | Name | Best multiple | Move | Days to cover | Short interest change | Short-volume share | Off-exchange | Dark pool | Whale premium | Sweeps | Whale call share | Whale buying tilt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-04-17 | QQQ | 171x | +6% | 0 | 47 | 91 | 90 | 51 | 35 | 50 | 0 | 0 |
| 2026-04-10 | AMZN | 168x | +14% | 62 | 67 | 3 | 11 | 80 | 56 | 7 | 15 | 37 |
| 2025-10-10 | AMD | 71x | +31% | 0 | 64 | 3 | 47 | 88 | 52 | 2 | 54 | 40 |
| 2026-08-07 | SPY | 70x | +4% | 78 | 9 | 75 | 97 | 64 | 59 | 75 | 0 | 0 |
| 2025-08-08 | AAPL | 57x | +13% | 42 | 0 | 66 | 26 | 75 | 92 | 3 | 85 | 67 |
| 2025-06-20 | COIN | 50x | +27% | 0 | 59 | 94 | 74 | 87 | 0 | 3 | - | - |
| 2024-07-19 | AMD | 47x | -17% | 0 | 50 | 50 | 55 | 77 | 100 | 86 | 86 | 73 |
| 2025-05-16 | NVDA | 44x | +16% | 0 | 92 | 95 | 28 | 80 | 0 | 81 | 78 | 100 |
| 2024-03-08 | TSLA | 42x | -13% | - | - | - | - | - | - | - | - | - |
| 2026-04-24 | AMD | 40x | +25% | 60 | 89 | 97 | 46 | 88 | 74 | 18 | 20 | 21 |
| 2025-01-31 | NVDA | 40x | -16% | 92 | 59 | 88 | 2 | 31 | 82 | 94 | 82 | 67 |
| 2025-04-04 | AAPL | 39x | -14% | 47 | 27 | 69 | 15 | 100 | 63 | 71 | 70 | 76 |
