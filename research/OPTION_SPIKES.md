# What makes an option contract spike 10x-200x?

_29 December 2026. Code: `research/option_spikes.py`. Tables: `research/output/option_spikes.md`.
Tests: `tests/test_option_spikes.py`. Data: real expired weekly options from Alpaca (daily bars, Feb 2024 -
Dec 2026), cached in data/backtest/option_spikes.pkl._

## Set-up
Ten Reddit-favourite names (SPY QQQ NVDA TSLA AAPL AMD META AMZN PLTR COIN - chosen with hindsight, and
2024-26 was a strong bull market for most of them). Every week, at the close of one weekly expiry, buy the
calls and puts expiring at the next one (~5 trading days), 2%, 5% and 10% out of the money: 8,802 real
contracts. Entry = the day's last trade (not the ask); value at expiry = the in-the-money part at the stock's
close; "best" = the highest trade during the week (hindsight). Days where unrelated contracts all printed the
same price (e.g. $9.10 on 2024-06-07) are dropped as bad prints. Weeks with a stock split are skipped.

## How a spike happens (the mechanics)
1. **Leverage on a small price.** A 5%-out-of-the-money weekly call might cost $0.20 a share. If the stock
   ends 15% higher, the call is worth the 10% in-the-money part: on a $200 stock that is $20 - a 100x.
2. **A move far bigger than the price expected.** The option's price encodes an expected move (implied
   volatility). The 197 contracts that ended 10x+ had a median stock move of 13.6% in their direction, 2.3
   standard deviations of what was priced in; the rest moved 0.6.
3. **Moves that big happen more often than a bell curve says, but not enough to pay for all the tickets.**
   Weekly moves beyond 2 standard deviations: 7.0% of weeks (a bell curve says 4.6%); beyond 3: 1.1% (0.3%).
4. **Usually NOT earnings.** Only 4% of the 10x winners were in an earnings week (7% of all contracts): the
   price already expects a big earnings move. Example: NVIDIA rose 8.5% after its 21 Feb 2024 report and the
   10%-out-of-the-money call still expired worthless. The big winners came from surprises nobody priced in.
5. **Time is short.** Weekly options lose value fast, so the stock has to move big AND quickly.

## Base rates (all 8,802 contracts)
- 82% expired worthless; the median return was -100%.
- 2.2% ended 10x or more; 4.0% traded at 10x at some point during the week.
- Average return held to expiry -8% (-11% after paying ~$0.02 a share above the last trade).
- Calls 2-5% out of the money averaged +17% to +25% - the 2024-26 bull market in these hindsight names; puts
  lost 14-53%; SPY options lost 57% on average. Without the rally the calls would look like the puts.
- The cheapest tickets are the worst bets: under $0.10 a share, 99% expired worthless, 0.2% reached 10x,
  average -80% after the spread. The few 100x+ stories come from this bucket - survivorship bias in what
  gets posted.
- Selling at 10x whenever it was touched (an optimistic fill) still averaged -18% overall.

## The biggest winners and what moved them (catalysts from memory - verify before quoting)
| Contract | Paid -> at expiry | Stock move | Likely catalyst |
|---|---|---|---|
| AMD 10 Oct 2025 $180 call | $0.49 -> $34.90 (71x) | +30.5% | OpenAI-AMD chip deal, 6 Oct 2025 |
| COIN 16 May 2025 $220 call | $1.37 -> $46.46 (34x) | +33.7% | S&P 500 inclusion announced 12 May 2025 |
| NVDA 16 May 2025 $128 call | $0.17 -> $7.40 (44x) | +16.1% | US-China tariff pause, 12 May 2025 |
| TSLA 8 Nov 2024 $275 call | $1.24 -> $46.22 (37x) | +29.0% | US election, 5 Nov 2024 |
| AAPL 8 Aug 2025 $222.5 call | $0.12 -> $6.85 (57x) | +13.3% | Apple's extra US investment pledge, 6 Aug 2025 |
| NVDA 31 Jan 2025 $128 put | $0.20 -> $7.93 (40x) | -15.8% | DeepSeek sell-off, 27 Jan 2025 |
| SPY 4 Apr 2025 $528 put | $0.62 -> $22.72 (37x) | -9.1% | Tariff announcement, 2 Apr 2025 |
| AMZN 10 Apr 2026 $230 call | $0.05 -> $8.38 (168x) | +13.6% | not looked up |
| QQQ 17 Apr 2026 $642 call | $0.04 -> $6.85 (171x) | +6.2% | not looked up |
Every one is a news shock or a market-wide event: a deal, an index inclusion, an election, a policy change.
Unpredictable by design - if it could be predicted, the option would have been priced for it.

## Verdict
Spikes are real and follow one recipe: a cheap, short-dated, out-of-the-money option plus a surprise move of
2-4 standard deviations. They are not a strategy: buying them systematically lost money (-8% to -11% per
ticket on average, -80% for the cheapest), and the 2024-26 bull market flattered the calls. Research-only.

## Caveats
Daily bars only (no intraday timing, no bid/ask quotes); the "best" price assumes selling at the day's top;
10 names picked with hindsight; under three years of data; catalysts above are from memory, not checked
against news sources here.
