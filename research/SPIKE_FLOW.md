# Short selling, dark pools and "whale" option trades: did they flag the big option weeks?

_December 2026. Code: `research/spike_flow.py`. Full tables: `research/output/spike_flow.md`. This follows
`SPIKE_CAUSES.md`: the same 1,507 stock-weeks on SPY, QQQ, NVDA, TSLA, AAPL, AMD, META, AMZN, PLTR and COIN (February 2024
to December 2026), with weekly options bought 2%, 5% or 10% out of the money at the close before each week._

## The question

After the first study found that the usual warning signs didn't flag the big option weeks, the owner asked to add
short interest, market volume and whale activity, using free data only.

## The data (all free)

| Data | Source | How it's used without hindsight |
|---|---|---|
| Short interest (shares sold short, days to cover) | FINRA, twice a month | FINRA publishes it 7 business days after its date; used from the 8th trading day |
| Daily short volume | FINRA's daily files | Posted after the close, so only the 5 days *before* the entry day |
| Off-exchange share of trading | FINRA's daily files vs Alpaca's total volume | The 5 days before the entry day |
| Dark-pool share of trading | FINRA's weekly dark-pool (ATS) data | Only weeks already published (2-3 weeks late) |
| Market-wide volume | SPY's volume, Alpaca | Up to the entry close |
| Whale option trades | Every trade on the entry day in the six options we'd buy (9,998,267 trades) | Up to the entry close |

A **whale trade** here is a single trade of $25,000 or more in premium. A **sweep** is an order flagged as an intermarket
sweep, split across exchanges to fill fast; flow services treat sweeps as a sign of urgency. Alpaca keeps no history of
option bid and ask prices, so whether a whale **bought or sold** is guessed with the tick test: a trade above the previous
price counts as a buy, below as a sell. That's a rough guess.

## The test

Exactly the same as before, written down before running:

- a **big surprise** is a week when the stock moved more than 2 standard deviations of what its options expected (6.2%
  of weeks);
- each measure flags weeks against that stock's own past (its top or bottom 20%);
- to pass, flagged weeks need more big surprises with t of at least 2 (each market-wide week counted once), more in both
  halves of the period, and the bet it points to must make money after costs in both halves.

## Results: none of the 10 passed

| Warning sign | Flags when | Big surprises: flagged vs other weeks | t | Ticket return when flagged: 1st / 2nd half | Passes? |
|---|---|---|---|---|---|
| Heavily shorted | Days to cover in its top 20% | 6.5% vs 6.6% | -0.1 | -30% / -0% | no |
| Shorts adding or covering | Short interest up most -> put; down most -> call | 7.2% vs 6.2% | 0.8 | +29% / -12% | no |
| Short-volume tilt | Most of the off-exchange volume sold short -> put; least -> call | 7.4% vs 5.9% | 1.2 | +13% / +10% | no |
| Off-exchange heavy | Unusually much trading off-exchange | 7.9% vs 6.4% | 0.6 | +42% / -4% | no |
| Dark pools heavy | Unusually much trading in dark pools | 7.4% vs 5.7% | 1.1 | +30% / -8% | no |
| Market volume surge | SPY trading far more than usual | **3.3% vs 7.8%** | **-2.6** | -34% / -18% | no (fewer surprises) |
| Whale trades | Unusually much $25,000+ premium | 5.8% vs 6.8% | -0.6 | +47% / -22% | no |
| Sweeps | Unusually many sweeps | 7.4% vs 6.4% | 0.5 | +72% / -69% | no |
| Whales in calls or puts | Whale premium mostly calls -> call; mostly puts -> put | 7.0% vs 6.5% | 0.3 | -2% / -14% | no |
| Whales buying calls or puts | Net whale buying (tick test) -> that way | 7.6% vs 6.1% | 1.0 | +42% / -7% | no |

**What this shows:**

- **Whale activity didn't tell you anything.** Weeks with lots of big trades had slightly *fewer* surprises. Sweeps
  paid +72% a ticket in the first half and lost 69% in the second. When the whales leaned one way, big surprises went
  their way 3.4-3.8% of the time and the other way 3.6-3.8%: a coin flip.
- **Short sellers didn't either.** Heavily shorted weeks had the same rate of surprises as the rest (6.5% vs 6.6%).
- **The short-volume tilt came closest, and it's probably luck.** Its bets made money in both halves (+13% and +10%),
  but its main test was weak (t 1.2), the big moves went its way only slightly more often than against it (4.1% vs
  3.3%), and the tickets it picked beat an average call or put by an amount well within chance (t 0.6, a check added
  after the main test). With 22 measures tried across both studies, one looking like this is expected.
- **A market-wide volume surge means *fewer* surprises**, the same pattern as Fed weeks, fear spikes and heavy trading
  in the stock last time. When the whole market is busy, options are already expensive.
- **No tell before the biggest winners.** Before the DeepSeek week (an NVIDIA put that went 40x), the whale trades
  leaned to calls. Before the 171x QQQ call and the 168x Amazon call, they leaned to puts. Before OpenAI's AMD deal
  (71x), sweeps were near their lowest in AMD's history (2nd percentile).

## What this can't show

- **Real buy/sell sides.** The tick test is a guess. Historical bid and ask prices would settle it (a paid service,
  e.g. ThetaData).
- **New bets vs closing old ones.** That needs the history of open interest (how many contracts are open), which Alpaca
  doesn't keep.
- **The whole option chain.** I read every trade only in the six options this study buys, on the day it buys them.
  Flow services watch every strike and expiry.
- **Small, heavily shorted stocks.** Short squeezes mostly happen there, and these 10 names are lightly shorted (about
  1.5 days to cover).

## Caveats

- Ten popular names chosen today (hindsight), about three years of mostly rising markets.
- Option prices are last trades, not quotes, with $0.02 a share paid on top.
- Some measures flag more than 20% of weeks because the series trended: the dark-pool share rose from about 10% of
  trading in 2024 to about 16% in 2026, so recent weeks rank high against the past.
- FINRA's daily "short volume" is not short interest. About half of all off-exchange volume is reported as short
  (median 48%), mostly market makers hedging. That's why it's often misread online.

## Verdict

Short interest, dark pools and whale trades, the things option-flow sites sell, didn't flag the big weeks in free data.
Together with `SPIKE_CAUSES.md`, that's 22 warning signs tested and none passing. The big option wins come from news
nobody could time, and the busier everyone expects things to be, the more the options already charge.

Paid data (real buy/sell sides, open interest) could sharpen the whale test. Nothing here suggests it would change the
answer, so I wouldn't pay for it to chase spikes. Research-only (`spike_flow` in the register).
