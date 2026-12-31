# Buying last year's best S&P 500 stock each January

_December 2026. Code: `research/sp500_winner.py`. Full tables: `research/output/sp500_winner.md`. Press list with a
dated source per year: `research/sp500_winners.csv`. Owner's request (2026-12-31): "Test the performance of buying the
best performing stock of the previous year In January from the s&p500"._

## Verdict

**No reliable edge.** Buying the S&P 500's best stock of the year each January made a fortune from 2019 to 2026. From
2011 to 2018 it lost money while the market doubled, and the version fixed before running failed its test.

- **The real winners** (the stock the press named as the S&P 500's best each year; 15 years can be measured):
  $10,000 grew to about $1.5 million over 2011-2026, against about $64,000 in SPY over the same years. That total
  comes from one period:
  - **2011-2018:** $10,000 shrank to about $8,000 (-3.1% a year) while SPY doubled. The pick beat SPY in 2 of 7 years.
  - **2019-2026:** $10,000 grew to about $1.9 million (+93% a year), from AMD twice, Tesla, Devon, Nvidia, Palantir and
    SanDisk. The pick beat SPY in 7 of 8 years.
- **The test fixed before running** (the #1 among the 500 largest US companies each year) **failed**. It lost 2.3% a
  year against SPY's +13.3%, lost money in 7 of 16 years and fell 85% in its worst year (AMC, 2022).
- **Buying last year's top 10 instead of just the #1 did better:** +24.3% a year, and its worst year was -19%. That is
  the well-known momentum effect. But it wasn't the pre-set test, it's much weaker among profitable companies, and
  survivors-only prices flatter it.
- Nothing in the rule tells you whether the coming year will look like 2011-18 or like 2019-26.

## The real winners, year by year

Bought at the first open in January, sold at the last close of December, dividends included, 0.05% costs each way.

| Best S&P 500 stock of | Its gain that year | Held in | Return while held | SPY | Alternative pick (see caveats) |
|---|---|---|---|---|---|
| 2010 | Netflix +219% | 2011 | **-60.5%** | +1.1% | |
| 2011 | Cabot Oil & Gas +101% | 2012 | can't be measured | +13.9% | |
| 2012 | PulteGroup +188% | 2013 | +8.7% | +29.8% | |
| 2013 | Netflix +298% | 2014 | -7.0% | +13.9% | |
| 2014 | Southwest Airlines +126% | 2015 | +1.5% | +0.8% | |
| 2015 | Netflix +134% | 2016 | +13.5% | +13.9% | |
| 2016 | Nvidia +227% | 2017 | +86.0% | +20.9% | |
| 2017 | Align Technology +131% | 2018 | -6.0% | -4.9% | NRG +39.0% |
| 2018 | AMD +80% | 2019 | +154.5% | +33.3% | |
| 2019 | AMD +148% | 2020 | +95.6% | +17.7% | |
| 2020 | Tesla +743% | 2021 | +46.8% | +28.2% | Etsy +21.9% |
| 2021 | Devon Energy +196% | 2022 | +50.5% | -18.4% | |
| 2022 | Occidental Petroleum +119% | 2023 | -3.1% | +25.5% | |
| 2023 | Nvidia +239% | 2024 | +172.7% | +25.7% | |
| 2024 | Palantir +340% | 2025 | +133.2% | +17.1% | |
| 2025 | SanDisk +567% (since its February listing) | 2026 | +180.0% | +7.6% | Western Digital +99.3% |

"Its gain that year" is Yahoo's total return, except Cabot and SanDisk (as reported). In the year it was held, the
winner ranked in the top half of the 500 largest stocks in 10 of the 15 measurable years. In 2019-2026 it was in the
top quarter 7 times out of 8.

## Every version tested

| Version | Compound a year | Worst year | Beat SPY | Vs the average of the 500 (t) | 2011-18 | 2019-26 |
|---|---|---|---|---|---|---|
| Real winners (press list) | +39.8% | -60.5% | 9 of 15 | +44.8% (2.4) | -5.8% | +89.1% |
| Real winners, alternative picks | +38.6% | -60.5% | 9 of 15 | +40.8% (2.4) | +0.6% | +75.9% |
| **#1 of the 500 largest (the pre-set test)** | **-2.3%** | **-85.3%** | 7 of 16 | +2.1% (0.2) | -4.5% | +8.8% |
| #1, profitable companies only | +11.2% | -60.5% | 7 of 16 | +14.7% (1.0) | +10.8% | +18.6% |
| Top 5 of the 500 largest | +27.0% | -27.7% | 9 of 16 | +20.1% (2.2) | +9.1% | +31.2% |
| Top 10 of the 500 largest | +24.3% | -19.1% | 11 of 16 | +15.0% (2.0) | +5.1% | +24.9% |
| Top 10, profitable companies only | +14.6% | -27.3% | 10 of 16 | +5.4% (0.9) | +0.1% | +10.8% |
| Average of the 500 (equal weight) | +12.5% | -14.7% | 7 of 16 | | | |
| SPY | +13.3% | -18.4% | | +0.9% (0.9) | -0.6% | +2.4% |

The last two columns show how far each version beat the average of the 500 per year, in each half.

**The rule fixed before running:** the #1 must beat the average of the 500 by a margin with t of 2 or more, do so in
both halves, and beat SPY overall. The stand-in's #1 (the pre-set test) fails all three. The press-reported winners
fail the both-halves part (-5.8% a year in 2011-18). Counting only whole-year members by full-year return (NRG for 2017,
Etsy for 2020, Western Digital for 2025), they scrape past it at +0.6% a year in 2011-18. All of that comes from
holding NRG (+39%) instead of Align (-6%) in 2018. Even then, $10,000 grew to only about $11,900 in 2011-18, against
about $19,700 in SPY.

## How it was tested

- **The real winners** were collected from year-end press coverage, one dated source per year, all in the CSV. Each was
  checked against Yahoo's full-year return. They match to within about 3 points, except Netflix 2010 (the article came
  out before the year's last trading day) and Devon 2021 (+196% on Yahoo with dividends, +178% reported).
- **The stand-in for the index:** there's no list here of which companies were in the S&P 500 in past years. So each
  December the test ranks the 500 largest US companies, sized by the public-share value in their SEC filings, and buys
  the year's best performer. That also allows the top 10 and a fair benchmark: the average of the same 500 stocks, which
  share the same data gaps. Its #1 matches the press's only 3 times in 16, because the S&P hadn't admitted many of the
  companies the stand-in picks.
- **Profitable companies only** mimics S&P's rule that new members must be profitable (positive net income in the
  last reported year).
- Years: ranked 2010-2025, held 2011-2026 (to the 2026-12-30 close). Costs of 0.20% each way change nothing.

## What explains the difference

- **The stand-in's #1 was usually a speculative stock that the S&P hadn't admitted:** Tesla 2013, Nektar 2017, Twilio
  2018, Roku 2019, Plug Power 2020, AMC 2021, Coinbase 2023, AppLovin 2024, EchoStar 2025. Many crashed the next year
  (AMC -85%, Nektar -45%, Plug Power -19%). The typical #1 ranked only at the 36% mark of the 500 the next year; a few
  huge years held up its average. The S&P's own rules (profits, a selection committee) kept most of them out at the
  time. The real winners that kept rising rode long trends: chips (AMD, Nvidia), the 2021-22 oil rebound (Devon), AI
  (Nvidia, Palantir) and memory chips (SanDisk).
- **Top 10 beats the single #1.** This is the well-known momentum effect: recent winners tend to keep winning a little
  for a while. A basket spreads the bet, so the -60% to -85% years disappear (the worst was -19%). But limited to
  profitable companies, the top 10 roughly matched the average stock in 2011-18. And the survivors-only data (below) flatters
  baskets of volatile winners. The desk's own momentum research (`research/MOMENTUM_SLEEVE.md`) is the better-tested
  version of this idea.
- **Holding for less than a year:** the top 10 stays ahead of the average stock whether held 1, 3, 6 or 12 months
  (t 1.5 to 2.7), which fits the momentum effect. The single #1 jumps around (t 0.2 to 2.3, best when held 3 months).
  None of these was the pre-set test.

## Caveats

1. **Survivors only.** Prices come from Yahoo under today's tickers, so companies bought out or bankrupt since then are
   missing: roughly 170 of the 500 largest in 2010 (a few of those are filing errors, not missing companies), and 17 in
   2025. That usually flatters the results, most of all for baskets of volatile past winners, since the winners that
   later collapsed are among the missing. The press list is less affected: its picks are known, and only Cabot lacks
   prices.
2. **2011's real winner can't be measured.** Cabot Oil & Gas (later Coterra) merged into Devon on 7 May 2026, and
   Yahoo no longer has its prices. Its annual report on sec.gov would probably show its 2012 return, but sec.gov turns
   away requests without a contact email, and I didn't add yours. Yahoo had also lost the history of 28 companies that
   still trade or traded recently, e.g. Roku and MarketAxess. Alpaca's prices (from 2016) filled 23 of them, which made
   Roku, not Snap, the stand-in's #1 for 2019. Before 2016 they stay missing.
3. **"The best stock" depends on the definition in 3 years.** 2017: Motley Fool's list of 28 December named Align, but
   by full-year return NRG was slightly ahead (+133.7% vs +131.1%). 2020: Tesla joined the index on 21 December; Etsy,
   added in September, was the best otherwise. 2025: SanDisk only listed in February (it joined in November); Western
   Digital was the best full-year member. Both versions are shown above.
4. **Data checks were added after the first run.** Some SEC filings tag the public-share value 1,000x or even
   1,000,000x too big (MGT Capital 2017, Qualcomm 2011), and the first run picked such a company. The fix compares each
   company's trading volume with its size and divides the size by 1,000 where the trading is far too small for it. One
   price history spliced across a bankruptcy (Oasis/Chord Energy, 2020) is left out. The pass rule didn't change.
   Some floats are tagged 1,000x too small instead (e.g. GE 2011, Duke Energy 2022), which leaves those companies out of
   the 500. They aren't corrected, because genuinely heavy trading (Carvana 2022) looks the same, and none of them would
   have made a year's top 10.
5. **16 years is 16 single-stock bets.** A Sharpe ratio from 16 yearly returns is uncertain by about +-0.5. Taxes are
   ignored.

Research only (`sp500_winner` in `register.RESEARCH_METHODS`); nothing on the desk changes.
