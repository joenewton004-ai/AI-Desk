# Trading options after a sharp fall in their price

_December 2026. Code: `research/option_drops.py`. Full tables: `research/output/option_drops.md`._

## The question

When an option's price has just crashed, is it a bargain that bounces back, or does it keep falling? The same numbers
answer a question many option holders face: after an option you own has halved, should you hold it or sell it?

## The data

- **Options:** weekly options on the same 10 names as the spike studies (SPY, QQQ, NVDA, TSLA, AAPL, AMD, META, AMZN,
  PLTR, COIN). Each was picked four weeks before expiry, 2%, 5% or 10% out of the money, calls and puts, and followed
  every trading day to expiry. That's 7,458 options with usable prices, February 2024 to December 2026.
- **Prices:** Alpaca's real trades. Alpaca keeps no history of bid and ask prices.
- **Which price each day:** the day's average trade price, weighted by size (VWAP). That way one odd trade can't
  create a fake crash or a fake bounce.

## The test (fixed before running)

- **A sharp decline:** an option's average price fell 50% or more from one day to the next. There were 5,276 cases,
  on 620 different days. To count, the option had to:
  - cost at least $0.20 the day before;
  - trade at least 100 contracts on both days;
  - have at least 5 trading days left to expiry.
- **The trade:** buy at the next day's average price plus $0.02 a share; sell 3 trading days later at the average price
  minus $0.02.
- **The comparison:** similar options that hadn't just crashed. Same stock, call or put, distance from the stock
  price, days left, and half of the period.
- **To pass as a bounce:** beat similar options with t of at least 2, in both halves, and make money after costs in
  both halves.
- **To pass as "keeps falling":** do worse than similar options with t of -2 or below, in both halves, and selling the
  option must make money after costs in both halves.

## Results: neither passes

| | Buying for 3 days | Typical (median) | Made money | Vs similar options (t) | Selling for 3 days | Passes? |
|---|---|---|---|---|---|---|
| After a 50%+ one-day fall | **-25%** (both halves: -23%, -27%) | -66% | 20% | -9% (-1.7) | -3% (-7%, +1%) | no, either way |
| Check: 70%+ below the 5-day high | -19% | -64% | 20% | -1% (-0.3) | -6% | no |
| After a 50%+ fall, $0.05 a share costs | -34% | -75% | 18% | -10% (-2.1) | -33% | no |
| All other option-days | -6% | | | | | |

## What this shows

- **A crashed option is no bargain.**
  - Buying one lost 25% on average over the next 3 days, and the typical one lost another two-thirds.
  - One in five made money.
  - Only 16% ever got back to their price before the fall, and 90% expired worthless.
- **Most of that is simply what cheap options do.** After a 50% fall, the option is further from the stock price,
  with less time left, and options like that lose money anyway.
  - Against similar options, the crashed ones did 9% worse over 3 days, which isn't reliably different (t -1.7).
  - Over one day they did 6% worse (t -2.9, lower in both halves), but one day wasn't the test fixed in advance.
  - Before costs the gaps shrink: 3% worse over a day (t -1.5) and 6% over 3 days (t -1.2). Much of the gap is just
    costs, which take a bigger slice of a cheap option.
- **The stock didn't bounce either.** In the 3 days after buying, it moved 0.06% in the option's favour on average.
  On the drop day itself it had moved 3.2% against the option (median).
- **Selling them didn't pay either.** Over 3 days it averaged -3%: -7% in the first half and +1% in the second.
  - Selling won 72% of the time, collecting a typical 42% of the premium.
  - The 1.5% of cases that rebounded 5x or more wiped out those wins; without them, selling would have averaged +13%.
  - Costs did the rest. After the fall the typical option cost $0.56, and 30% cost under $0.25, so $0.02 a share each
    way is a big slice.
- **The big rebounds came from the same news shocks as the spike study.**
  - A META call bought at $0.29 the day after a 72% fall rose 30-fold in 3 days, in the rally after the US-Iran
    ceasefire of April 2026.
  - An NVIDIA put bought at $0.20 rose 29-fold in the DeepSeek sell-off of January 2025.
  - Coinbase calls rose 25-fold after the Senate passed the stablecoin bill in June 2025.
  - Nothing in the crash itself pointed to these.
- **Why options fall that fast:**
  - 85% of the drop came from the stock moving against the option.
  - About 10% came from one day of time decay, and 6% from implied volatility falling (options getting cheaper for
    the same stock price).
  - Earnings caused 10% of the crashes, and those did worst afterwards: -35% over 3 days, with 12% getting back to their
    pre-fall price.
- **The further out of the money and the closer to expiry, the worse:**
  - options 15% or more out of the money on the drop day lost 36% over 3 days, and 97% expired worthless;
  - options with 5-7 trading days left lost 40%.

## Holding an option that just crashed

Holding one for 3 more days lost 25% on average. Held to expiry, the average was -19% and the typical outcome was
worthless. That's no worse than similar options (+11%, t 0.7), because a few hit big.

So the crash itself doesn't make a rebound more or less likely. Afterwards it's simply a cheap, far out-of-the-money
option, and most of those expire worthless. Whether to keep it is the same question as whether you'd buy that option
fresh at today's price.

## Caveats

- **Average prices, not real fills.** There's no bid and ask history, so costs are a flat $0.02 (and $0.05) a share.
  Real spreads on cheap options are often wider.
- **Hindsight names.** These are 10 popular stocks chosen today, over about 3 mostly rising years. Calls did better
  than puts largely because of the rally.
- **Not the last week.** Options in their final week (fewer than 5 trading days left) aren't in the test; in the spike
  study, 82% of those expired worthless anyway.
- **Daily data.** Crashes and bounces within the day aren't measured. Alpaca has minute bars for options since
  February 2024 if that's worth testing.

## Verdict

There's no edge either way. After a sharp fall an option usually keeps losing value and expires worthless, but not
predictably more than similar cheap options. Rare big rebounds then make selling them a losing bet too, after costs.
Research-only (`option_drops` in the register).

_Corrected 2026-12-29. The first version put selling at -12% over 3 days (-82% at $0.05 costs). A few sales that
brought in less than a cent a share after costs distorted the average, because each sale's result is divided by its
premium. A sale now needs at least $0.01 a share of premium. The verdict is unchanged. Before-cost comparisons were
added at the same time._
