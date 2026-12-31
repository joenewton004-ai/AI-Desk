# Buying last year's best S&P 500 stock each January

_December 2026. Code: `research/sp500_winner.py`. Full tables: `research/output/sp500_winner.md`. Press list with a
dated source per year: `research/sp500_winners.csv`. Owner's request (2026-12-31): "Test the performance of buying the
best performing stock of the previous year In January from the s&p500"; follow-ups: what GBP 10,000 would have become,
what to buy in January 2027, and "Compare choosing top 1 stock, top 5 and top 10". All figures to the 2026-12-31 close._

## Verdict

**Not a reliable edge.** Buying the S&P 500's best stock of the year each January made a fortune from 2019 to 2026,
but from 2011 to 2018 it roughly broke even while the market more than doubled. The version fixed before running
failed its test.

- **The real winners** (the stock the press named as the S&P 500's best each year, 2010-2025):
  $10,000 grew to about $2.0 million over 2011-2026, against about $73,000 in SPY. That total comes from one period:
  - **2011-2018:** $10,000 ended at about $10,500 (+0.7% a year) while SPY grew to about $22,500. The pick beat SPY in
    3 of 8 years.
  - **2019-2026:** $10,000 grew to about $1.9 million (+92% a year), from AMD twice, Tesla, Devon, Nvidia, Palantir and
    SanDisk. The pick beat SPY in 7 of 8 years.
- **The test fixed before running** (the #1 among the 500 largest US companies each year) **failed**. It lost 2.3% a
  year against SPY's +13.2%, lost money in 7 of 16 years and fell 85% in its worst year (AMC, 2022).
- **Buying last year's top 5 or top 10 instead of just the #1 did far better** (+26.9% and +24.2% a year), because a
  basket avoids the -85% years. That is the well-known momentum effect. But it wasn't the pre-set test, it swung far
  more than SPY and didn't beat it per unit of risk, it's much weaker among profitable companies, and survivors-only
  prices flatter it. See "Top 1 vs top 5 vs top 10" below.
- Nothing in the rule tells you whether the coming year will look like 2011-18 or like 2019-26.

## The real winners, year by year

Bought at the first open in January, sold at the last close of December, dividends included, 0.05% costs each way.

| Best S&P 500 stock of | Its gain that year | Held in | Return while held | SPY | Alternative pick (see caveats) |
|---|---|---|---|---|---|
| 2010 | Netflix +219% | 2011 | **-60.5%** | +1.1% | |
| 2011 | Cabot Oil & Gas +101% | 2012 | +31.2% (from its annual report) | +13.9% | |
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
| 2025 | SanDisk +567% (since its February listing) | 2026 | +174.2% | +6.7% | Western Digital +95.5% |

"Its gain that year" is Yahoo's total return, except Cabot and SanDisk (as reported). In the year it was held, the
winner ranked in the top half of the 500 largest stocks in 11 of the 16 years. In 2019-2026 it was in the top quarter 7
times out of 8.

## GBP 10,000 for a UK investor

Changed into dollars once at the end of 2010 (GBP/USD 1.5437), kept in dollars, valued in pounds at each year-end. The
dollar gained 22% on the pound by 31 December 2026 (1.2677), which adds 22% to every line; it could as easily have gone
the other way. No currency-exchange fees or taxes are included.

| Version | End of 2011 | End of 2018 | End of 2026 | Worst fall (year-ends) |
|---|---|---|---|---|
| Real winners (press list) | GBP 3,955 | GBP 12,828 | **GBP 2,385,292** | -60.5% |
| Real winners, alternative picks | GBP 3,955 | GBP 18,980 | GBP 2,089,248 | -60.5% |
| #1 of the 500 largest (the pre-set test) | GBP 3,955 | GBP 9,903 | GBP 8,378 | -87.6% |
| Top 10 of the 500 largest | GBP 10,360 | GBP 38,977 | GBP 388,865 | -12.7% |
| Average of the 500 (equal weight) | GBP 9,991 | GBP 28,162 | GBP 78,954 | -4.5% |
| SPY | GBP 10,126 | GBP 27,351 | GBP 88,631 | -8.6% |

- The first year set the tone: Netflix fell 60% in 2011, so GBP 10,000 became about GBP 4,000. The real-winner list
  didn't get back above GBP 10,000 until 2017, six years later.
- Falls are measured at year-ends only; falls within a year were deeper (month-end falls are in the next section).
- In a Stocks & Shares ISA the gains would be free of UK tax. Outside one, capital gains tax on each December sale would
  take a large cut, because this rule sells everything every year.

## Top 1 vs top 5 vs top 10

Each January: last year's 1, 5 or 10 best performers among the 500 largest US companies, equal amounts, held all year
(0.05% costs each way). GBP 10,000 changed into dollars once at the end of 2010. "Worst fall" is the deepest drop from a
previous high at any month-end, in pounds.

| Basket | GBP 10,000 became | A year | 2011-18 | 2019-26 | Worst year | Years lost money | Worst fall | Sharpe |
|---|---|---|---|---|---|---|---|---|
| **Top 1** (the pre-set test) | GBP 8,378 | -2.3% | -2.5% | -2.1% | -85.3% | 7 of 16 | -94.9% | 0.23 |
| **Top 5** | GBP 549,970 | +26.9% | +17.0% | +37.6% | -27.7% | 4 of 16 | -53.4% | 0.75 |
| **Top 10** | GBP 388,865 | +24.2% | +15.7% | +33.3% | -19.1% | 2 of 16 | -39.5% | 0.78 |
| Top 1, profitable companies only | GBP 68,561 | +11.4% | +6.1% | +17.0% | -60.5% | 7 of 16 | -74.8% | 0.39 |
| Top 5, profitable companies only | GBP 185,604 | +18.6% | +9.6% | +28.3% | -29.2% | 6 of 16 | -51.5% | 0.59 |
| Top 10, profitable companies only | GBP 106,662 | +14.5% | +10.1% | +19.1% | -27.3% | 3 of 16 | -45.2% | 0.56 |
| SPY | GBP 88,631 | +13.2% | +10.7% | +15.8% | -18.4% | 2 of 16 | -15.1% | 0.89 |
| Real winners (press #1), for comparison | GBP 2,385,292 | +39.1% | +0.7% | +92.1% | -60.5% | 4 of 16 | -74.8% | 0.76 |

- **Spreading the bet is what matters.** Going from 1 stock to 5 removes the -60% to -85% years. Going from 5 to 10
  gives up about 3 points a year for a smaller worst fall (-53% to -40%) and fewer losing years (4 to 2). Per unit of
  risk the two are the same (Sharpe 0.75 vs 0.78, well inside the +-0.5 uncertainty of 16 years).
- **None of them beats SPY per unit of risk.** SPY has the best Sharpe in the table (0.89). The baskets earned more by
  taking much bigger swings: the top 5 fell 53% from its high (November 2021 to May 2023) and the single stock 95%
  (January 2021 to January 2024). SPY's worst month-end fall in pounds was 15% (COVID, early 2020); in dollars it was
  24% (2022), but the pound fell at the same time, which cushioned a UK investor. In dollars the top 5 and top 10 fell
  57% and 44% (2021-23).
- **It happened again this year.** The top 10 bought in January 2026 (EchoStar, Western Digital, AST SpaceMobile,
  Micron, Seagate, Celestica, Robinhood, Ciena, Rocket Lab, Newmont) was up 99% in pounds by the end of June, led by the
  memory and storage makers, then gave back most of it in the autumn chip sell-off (-40% from June to November) and
  ended the year +26%.
- **Among profitable companies the baskets only won in 2019-26.** The profit rule mimics how the S&P admits new members,
  and its #1 matches the press-reported winner in 6 of 16 years (the 500 largest: 3). There, the top 5 and top 10 made
  +9.6% and +10.1% a year in 2011-18, against SPY's +10.7%.
- **Only the #1 was fixed in advance.** Picking 5 or 10 now, after seeing this table, is the overfitting trap: in 16
  years with one reshuffle a year, a 3-point gap between the top 5 and top 10 is noise. Year-by-year returns for every
  basket are in `research/output/sp500_winner.md`.

## The picks for January 2027

Ranked on the final 2026 close (31 December). **Moderna (MRNA)** is the #1 by a wide margin: +765% in 2026, against
+188% for the next stock (Okta). The press reported +751% to 29 December, citing the Phase 3 melanoma result for Moderna
and Merck's personalized cancer vaccine on 19 August 2026, when the stock rose 177% in one day. Moderna lost money in
its last reported year.

The stand-in isn't the S&P 500, so the names near the top were checked against S&P Dow Jones Indices announcements on
31 December 2026. Glaukos (+142%, 7th in the stand-in) moved up to the S&P MidCap 400, not the S&P 500, so it's left
out. Okta (joined the S&P 500 on 4 November 2026), Bloom Energy (21 September) and SharkNinja (2 December) are members.

| Basket | Buy (equal amounts) |
|---|---|
| Top 1 | Moderna |
| Top 5 | Moderna, Okta, Dell, SanDisk, Palo Alto Networks |
| Top 10 | the top 5 + Fortinet, Micron, Valero, Bloom Energy, Marathon Petroleum |
| Top 5, profitable companies only | Okta, Dell, SanDisk, Palo Alto Networks, Fortinet |
| Top 10, profitable companies only | that top 5 + Micron, Valero, Marathon Petroleum, Seagate, SharkNinja |

- Bloom Energy (+136.6%) and Marathon Petroleum (+136.5%) are a near tie for the last places.
- SanDisk's profit is unknown here (no full year of filings since its February 2025 listing) and counts as profitable.
- A published year-end list may order these slightly differently: FourWeekMBA's list to 24 December had SanDisk #2
  and Dell #3. Only the names near the top were checked against the index announcements.
- Under the rule: buy at the open on Monday 4 January 2027 (2:30pm UK time) and sell at the close on Friday 31 December
  2027.

What happened next to past winners that rose more than 500% in their year: Tesla (2020) +47%, Plug Power (2020) -19%,
AMC (2021) -85%, AppLovin (2024) +103%, SanDisk (2025) +174%. Three up and two down, all by large amounts.

## Every version tested

| Version | Compound a year | Worst year | Beat SPY | Vs the average of the 500 (t) | 2011-18 | 2019-26 |
|---|---|---|---|---|---|---|
| Real winners (press list) | +39.1% | -60.5% | 10 of 16 | +42.5% (2.4) | -3.4% | +88.5% |
| Real winners, alternative picks | +37.9% | -60.5% | 10 of 16 | +38.9% (2.5) | +2.2% | +75.5% |
| **#1 of the 500 largest (the pre-set test)** | **-2.3%** | **-85.3%** | 7 of 16 | +2.1% (0.2) | -4.5% | +8.8% |
| #1, profitable companies only | +11.4% | -60.5% | 7 of 16 | +14.9% (1.0) | +10.8% | +18.9% |
| Top 5 of the 500 largest | +26.9% | -27.7% | 9 of 16 | +20.0% (2.2) | +9.1% | +31.0% |
| Top 5, profitable companies only | +18.6% | -29.2% | 10 of 16 | +12.1% (1.3) | +1.6% | +22.5% |
| Top 10 of the 500 largest | +24.2% | -19.1% | 11 of 16 | +14.9% (2.0) | +5.1% | +24.8% |
| Top 10, profitable companies only | +14.5% | -27.3% | 10 of 16 | +5.4% (0.9) | +0.1% | +10.7% |
| Average of the 500 (equal weight) | +12.4% | -14.7% | 7 of 16 | | | |
| SPY | +13.2% | -18.4% | | +0.9% (0.9) | -0.6% | +2.4% |

The last two columns show how far each version beat the average of the 500 per year, in each half.

**The rule fixed before running:** the #1 must beat the average of the 500 by a margin with t of 2 or more, do so in
both halves, and beat SPY overall. The stand-in's #1 (the pre-set test) fails all three. The press-reported winners
fail the both-halves part (-3.4% a year in 2011-18). The alternative picks (whole-year members by full-year return:
NRG for 2017, Etsy for 2020, Western Digital for 2025) pass all three on paper. But their 2011-18 margin (+2.2% a year)
comes entirely from holding NRG (+39%) instead of Align (-6%) in 2018, and in money terms they still trailed SPY in
2011-18: $10,000 grew to about $15,600, against about $22,500 in SPY.

## How it was tested

- **The real winners** were collected from year-end press coverage, one dated source per year, all in the CSV. Each was
  checked against Yahoo's full-year return. They match to within about 3 points, except Netflix 2010 (the article came
  out before the year's last trading day) and Devon 2021 (+196% on Yahoo with dividends, +178% reported).
- **The stand-in for the index:** there's no list here of which companies were in the S&P 500 in past years. So each
  December the test ranks the 500 largest US companies, sized by the public-share value in their SEC filings, and buys
  the year's best performer. That also allows the top 10 and a fair benchmark: the average of the same 500 stocks, which
  share the same data gaps. Its #1 matches the press's only 3 times in 16, because the S&P hadn't admitted many of the
  companies the stand-in picks (6 times among profitable companies).
- **Profitable companies only** mimics S&P's rule that new members must be profitable (positive net income in the
  last reported year).
- Years: ranked 2010-2025, held 2011-2026 (to the 2026-12-31 close). Costs of 0.20% each way change nothing.

## What explains the difference

- **The stand-in's #1 was usually a speculative stock that the S&P hadn't admitted:** Tesla 2013, Nektar 2017, Twilio
  2018, Roku 2019, Plug Power 2020, AMC 2021, Coinbase 2023, AppLovin 2024, EchoStar 2025. Many crashed the next year
  (AMC -85%, Nektar -45%, Plug Power -19%). The typical #1 ranked only at the 36% mark of the 500 the next year; a few
  huge years held up its average. The S&P's own rules (profits, a selection committee) kept most of them out at the
  time. The real winners that kept rising rode long trends: chips (AMD, Nvidia), the 2021-22 oil rebound (Devon), AI
  (Nvidia, Palantir) and memory chips (SanDisk).
- **The top 5 and top 10 beat the single #1.** This is the well-known momentum effect: recent winners tend to keep
  winning a little for a while. A basket spreads the bet, so the -60% to -85% years disappear (the top 10's worst was
  -19%). But limited to profitable companies, the top 10 roughly matched the average stock in 2011-18. And the
  survivors-only data (below) flatters baskets of volatile winners. The desk's own momentum research
  (`research/MOMENTUM_SLEEVE.md`) is the better-tested version of this idea.
- **Holding for less than a year:** the top 10 stays ahead of the average stock whether held 1, 3, 6 or 12 months
  (t 1.5 to 2.7), which fits the momentum effect. The single #1 jumps around (t 0.2 to 2.3, best when held 3 months).
  None of these was the pre-set test.

## Caveats

1. **Survivors only.** Prices come from Yahoo under today's tickers, so companies bought out or bankrupt since then are
   missing: roughly 170 of the 500 largest in 2010 (a few of those are filing errors, not missing companies), and 17 in
   2025. That usually flatters the results, most of all for baskets of volatile past winners, since the winners that
   later collapsed are among the missing. The press list is less affected: its picks are known.
2. **Cabot's 2012 comes from its annual report, not prices.** Cabot Oil & Gas (later Coterra) merged into Devon on 7
   May 2026, and neither Yahoo nor Alpaca has its 2012 prices. Its FY2012 10-K stock performance graph ($100 at the end
   of 2007, dividends reinvested) shows $190.32 at the end of 2011 and $249.96 at the end of 2012: +31.3%, year-end to
   year-end rather than from the first January open. The same table gives the S&P 500 +16.0% for 2012, which matches the
   index's known result. Yahoo had also lost the history of 28 companies that still trade or traded recently, e.g. Roku
   and MarketAxess. Alpaca's prices (from 2016) filled 23 of them, which made Roku, not Snap, the stand-in's #1 for
   2019. Before 2016 they stay missing.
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
5. **16 years is 16 single-stock bets.** A Sharpe ratio from 16 yearly returns is uncertain by about +-0.5.

Sources for the January 2027 section (news, checked 2026-12-31; verify before relying on them):
[Motley Fool, 17 Dec 2026](https://www.fool.com/investing/2026/12/17/why-moderna-soared-today/),
[FinanceFeeds](https://financefeeds.com/moderna-stock-up-751-percent-2026-melanoma/),
[historyofmarket.com](https://historyofmarket.com/sp500/best-performing-stocks/),
[FourWeekMBA](https://fourweekmba.com/best-sp-500-stocks-2026/). S&P 500 membership (S&P Dow Jones Indices):
[Okta, 30 Oct 2026](https://press.spglobal.com/2026-10-30-Okta-Set-to-Join-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600)
(also Glaukos to the MidCap 400),
[Bloom Energy, 4 Sep 2026](https://press.spglobal.com/2026-09-04-Bloom-Energy%2C-Illumina%2C-and-Everpure-Set-to-Join-S-P-500-Others-to-Join-S-P-100%2C-S-P-MidCap-400%2C-and-S-P-SmallCap-600),
SharkNinja ([Boston Globe, 27 Nov 2026](https://www.bostonglobe.com/2026/11/27/business/needham-based-sharkninja-joins-ranks-sp-500/)).
Cabot's 10-K:
https://www.sec.gov/Archives/edgar/data/0000858470/000104746913001948/a2212957z10-k.htm

Research only (`sp500_winner` in `register.RESEARCH_METHODS`); nothing on the desk changes. Not investment advice.
