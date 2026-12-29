# What caused the big option winners, and could anyone have known?

_December 2026. Code: `research/spike_causes.py`. Full tables: `research/output/spike_causes.md`. The news behind every
event, with a source link: `research/spike_catalysts.csv`. This follows `OPTION_SPIKES.md`: the same 10 names (SPY, QQQ,
NVDA, TSLA, AAPL, AMD, META, AMZN, PLTR, COIN), real weekly options from Alpaca, February 2024 to December 2026, each
bought 2%, 5% or 10% out of the money at the close of the previous weekly expiry._

## The question

The owner asked: what caused the big moves behind the 10x options, how could people have known, and what measures can
be used to spot them?

## Short answer

- **Mostly surprises.** 126 stock-weeks had an option end 10x or more (in 64 different weeks). For 72 of them (57%)
  the news had no date anyone knew in advance: a deal, a war or ceasefire, a policy shock, a peer's bombshell. Another
  36 (29%) came from a date that was known but whose outcome wasn't (tariff day, a Senate vote, a peer's results, a
  jobs report). Only 18 (14%) came from the company's own scheduled event or a fixed national date.
- **Known dates don't help, because the options already price them.** The scheduled events had the biggest stock moves
  (median 17%) but the smallest surprise against what the options expected (median 2.1 standard deviations against
  2.2 for unscheduled news). In earnings weeks the options priced a 9.9% move (median); the actual median move was 6.4%.
- **None of the 12 "warning signs" passed** the test fixed before running. Three pointed the *other* way: after
  unusual stock volume, when short-term fear spikes (VIX above the 3-month VIX), and in Fed or election weeks, big
  surprises were *rarer*, because that is exactly when everyone expects action and options are already expensive.
- **So people mostly couldn't have known.** The Reddit wins are real, but they are the visible few out of many cheap
  tickets that expired worthless (82% of all tickets in `OPTION_SPIKES.md`).

## Part 1: what caused them

**How much was the whole market?** A fixed rule split each event by how much of the move the market (SPY) and the
stock's sector (chips = SMH for NVDA and AMD; Bitcoin for COIN) explain, using each name's measured sensitivity to them:

| Kind | Events | Median stock move | What it means |
|---|---|---|---|
| Market-wide | 51 | 9.9% | The whole market moved (tariffs, the Iran war, AI selloffs) |
| Stock-specific | 63 | 13.5% | Mostly the company's own news |
| Sector (chips) | 6 | 15.1% | A chip-industry move |
| Crypto | 6 | 20.6% | Coinbase moving with Bitcoin |

**What was the news?** I looked up each week's news (web searches on 2026-12-29, one source a row). By type:

| News type | Events | Date known in advance? (yes / partly / no) | Examples |
|---|---|---|---|
| Policy and politics | 24 | 3 / 12 / 9 | 'Liberation Day' tariffs (Apr 2025), the 2024 election, the Musk-Trump feud, Apple's $100B pledge and tariff exemption |
| Peer or industry news | 21 | 0 / 13 / 8 | DeepSeek (Jan 2025), Broadcom's guidance (Jun 2026), Intel's results lifting AMD (Apr 2026) |
| Company news | 17 | 0 / 2 / 15 | OpenAI's chip deal with AMD (Oct 2025), Meta's Muse assistant (Sep 2026), Tesla ending SpaceX merger talks (Dec 2026) |
| Geopolitics | 16 | 0 / 0 / 16 | The Israel-Iran ceasefire (Jun 2025), the 2026 Iran war and the hopes it was ending |
| No single cause | 15 | 0 / 0 / 15 | Rebounds after a crash, rotations between sectors |
| Economic data and the Fed | 11 | 5 / 6 / 0 | Weak manufacturing data (Sep 2024), a half-point Fed cut (Sep 2024) |
| Earnings and results | 10 | 7 / 1 / 2 | Tesla Q3 2024 (+22% in a day), Palantir Q2 2026 (+40% in a week), Amazon Q2 2026 |
| Crypto | 4 | 0 / 0 / 4 | Bitcoin rallies and slides |
| Other (analyst calls, product events, index changes, court cases) | 8 | 3 / 2 / 3 | Coinbase joining the S&P 500 (May 2025) |

"Partly" means a known date whose result wasn't known (tariff day, a scheduled vote, someone else's results, a jobs
report). I rated my confidence in each cause: 73 high, 40 medium, 13 low.

**The 12 biggest winners:**

| Week to | Option | Best multiple | Stock move | Cause | Date known? |
|---|---|---|---|---|---|
| 17 Apr 2026 | QQQ | 171x | +6% | Hopes the Iran war was ending ([PBS](https://www.pbs.org/newshour/economy/wall-street-hits-record-as-sp-500-continues-2-week-rally-boosted-by-hopes-for-iran-wars-end)) | no |
| 10 Apr 2026 | AMZN | 168x | +14% | Jassy's shareholder letter on AWS AI revenue, plus the US-Iran ceasefire ([Yahoo Finance](https://finance.yahoo.com/markets/stocks/articles/stock-market-today-april-9-210506670.html)) | partly |
| 10 Oct 2025 | AMD | 71x | +31% | OpenAI's deal for up to 6 GW of AMD chips ([The Register](https://www.theregister.com/2025/10/06/openai_and_amd_join_forces)) | no |
| 7 Aug 2026 | SPY | 70x | +4% | Strong earnings; oil fell after planned attacks on Iran were called off ([LPL](https://www.lpl.com/research/blog/weekly-market-performance-august-7-2026.html)) | no |
| 8 Aug 2025 | AAPL | 57x | +13% | The $100B US pledge and a chip-tariff exemption ([The National](https://www.thenationalnews.com/business/2025/08/07/apple-stocks-100bn-investment/)) | no |
| 20 Jun 2025 | COIN | 50x | +27% | The Senate passed the GENIUS stablecoin bill ([Fortune](https://fortune.com/crypto/2025/06/20/crypto-stocks-soar-after-senate-passes-stablecoin-bill-circle-up-over-50/)) | yes |
| 19 Jul 2024 | AMD (put) | 47x | -17% | Tougher China chip rules weighed; Trump's Taiwan comments ([Al Jazeera](https://www.aljazeera.com/economy/2024/7/17/chip-stocks-shed-480bn-on-china-trade-fears-trumps-taiwan-comments)) | no |
| 16 May 2025 | NVDA | 44x | +16% | The US-China Geneva tariff truce and Saudi chip deals ([Fortune](https://fortune.com/2025/05/13/sp500-stock-market-erases-2025-losses-nvidia-jumps-deal-saudi-arabia/)) | partly |
| 8 Mar 2024 | TSLA (put) | 42x | -13% | Weak China sales and the Berlin factory stopped by arson ([Motley Fool](https://www.fool.com/investing/2024/03/08/why-tesla-stock-fell-this-week/)) | partly |
| 24 Apr 2026 | AMD | 40x | +25% | Intel's strong results lifted chip makers ([Finviz](https://finviz.com/news/347580/chip-stock-surges-to-record-highs-thanks-to-intel-halo-lift)) | partly |
| 31 Jan 2025 | NVDA (put) | 40x | -16% | DeepSeek's cheap AI model ([Bloomberg](https://www.bloomberg.com/news/articles/2025-01-27/asml-sinks-as-china-ai-startup-triggers-panic-in-tech-stocks)) | no |
| 4 Apr 2025 | AAPL (put) | 39x | -14% | 'Liberation Day' tariffs, then China matched them ([PBS](https://www.pbs.org/newshour/politics/markets-tumble-with-sp-and-dow-down-for-second-day-after-china-matches-trump-tariffs)) | partly |

The two biggest needed only a 6% and a 14% stock move. Cheap options a long way from the price, plus a move about 2.5
to 3 times what the options expected, is the recipe. Earnings are not on the list at all.

## Part 2: could anyone have known?

The fair test looks at **every** week, not just the winners. Picking out the winners and then noticing what came
before them is hindsight: you'd find "signs" before any group of weeks. So for each of the 1,507 stock-weeks I took 12
measures known at the close before the week, and asked whether the weeks they flagged had more **big surprises**.

A big surprise means the stock moved more than 2 standard deviations of what its options priced in. That happened in
6.2% of weeks (a bell curve would give 4.6%: big surprises are more common than textbooks suggest). The 5%
out-of-the-money strangle (a call and a put, betting on a big move either way) lost 5% a ticket on average after
costs, and the typical ticket lost everything.

Each measure had to meet all of these, written down before I ran it:

- the flagged weeks have more big surprises than the rest, with t of at least 2 (counting each market-wide week as one
  piece of evidence, not ten);
- more surprises in both halves of the period (Feb 2024 to Jun 2025, and Jul 2025 to Dec 2026);
- the ticket it points to made money after costs in both halves.

| Warning sign | Flags when | Big surprises: flagged vs other weeks | t | Ticket return when flagged: 1st / 2nd half | Passes? |
|---|---|---|---|---|---|
| Cheap options vs their own history | Implied volatility in its bottom 20% | 7.8% vs 6.3% | 0.8 | +40% / -32% | no |
| Cheap options vs recent swings | Implied vs actual volatility, bottom 20% | 6.4% vs 6.6% | -0.1 | +25% / -1% | no |
| "Calm before the storm" | Last 20 days calm vs the last 120 | 7.3% vs 6.4% | 0.4 | +22% / -14% | no |
| Expensive puts | Puts pricier than calls (skew top 20%) | 5.7% vs 6.9% | -0.9 | +1% / -16% | no |
| Unusual option volume | Volume far above its 8-week norm | 5.0% vs 6.7% | -1.2 | +31% / -44% | no |
| Unusual stock volume | 5-day volume far above the 60-day norm | **3.7% vs 7.4%** | **-2.5** | -42% / -20% | no (fewer surprises) |
| A rush into calls or puts | Calls or puts dominate the day's volume; bet that way | 8.2% vs 5.4% | 2.0 | +62% / -23% | no |
| Strong trend | Big 20-day move either way; bet it continues | 7.1% vs 6.4% | 0.3 | +95% / -12% | no |
| High fear | VIX in its top 20% of 5 years | 3.8% vs 6.5% | -1.1 | +14% / -6% | no |
| Fear spiking | VIX above the 3-month VIX | **2.2% vs 6.5%** | **-2.5** | +4% / -38% | no (fewer surprises) |
| Earnings week | Results due that week | 6.2% vs 6.2% | 0.0 | +10% / -2% | no |
| Fed or election week | A Fed decision or US election that week | **2.9% vs 6.9%** | **-2.5** | -25% / -46% | no (fewer surprises) |

**What this shows:**

- **The rush into calls or puts came closest, and it's probably luck.** Weeks where one side dominated the option
  volume did have more big surprises in both halves (t 2.0). But betting in that direction made +62% a ticket in the
  first half and lost 23% in the second, and the big moves went the crowd's way only slightly more often than against
  it (4.5% vs 3.8% of flagged weeks). With 12 measures tested, one at t 2 is about what chance gives.
- **The trend bet's +95% in the first half is the 2024 rally**, when buying calls on rising stocks paid. It lost in the
  second half.
- **When everyone expects action, the surprises are rarer.** After heavy stock volume, when the VIX jumps above the
  3-month VIX, and in Fed or election weeks, options already cost more, so a move big enough to beat them is less
  likely. Fed and election weeks priced a 5.2% move (median) and delivered 2.4%. The strangle lost 40% a ticket in
  those weeks, against about break-even in ordinary weeks.
- **Earnings are fully priced on average.** Earnings weeks had exactly the same rate of big surprises as other weeks.

## The measures, explained

These are the measures traders use to size up a possible spike, and how they did here:

- **Implied move**: the move the options are pricing for the week. Roughly the cost of the at-the-money call plus put,
  as a share of the stock price; or implied volatility x the square root of (days / 365). With implied volatility at
  50%, a week's implied move is about 6.9%.
- **Surprise (z-score)**: the actual move divided by the implied move. This, not the size of the move, decides whether
  an option pays. The 10x winners needed a surprise of about 2 to 4.
- **IV rank / percentile**: today's implied volatility against its own past. Low means options are cheap. It didn't
  predict surprises here.
- **Implied vs actual (realised) volatility**: are options cheap or dear compared with how much the stock has really
  been moving? No help here.
- **Skew**: how much more puts cost than calls. It shows fear, but it didn't predict which way or how far.
- **Unusual options activity and the put/call ratio**: volume far above normal, or lopsided toward calls or puts. This
  came closest (above), but not reliably, and it didn't tell you the direction.
- **VIX level and VIX vs VIX3M (term structure)**: market-wide fear. High or spiking fear came with *fewer* surprises,
  because options were already expensive.
- **The event calendar**: earnings (SEC 8-K item 2.02), Fed meetings, elections, economic data, peers' results,
  scheduled votes. It tells you *when* a move might come, never which way or how far, and the options already know it.

**What couldn't be tested here:** open interest (Alpaca gives only today's figure, not the history), dealer gamma
exposure (needs open interest by strike), short interest (FINRA publishes it twice a month; not available here),
trade-by-trade order flow such as "sweeps" (needs tick data), and news or social-media sentiment.

## Caveats

- **Ten popular names, chosen today.** They're the ones Reddit talks about because they moved; that's hindsight.
- **About three years, in a bull market with a few shocks.** Market-wide weeks move many names together, so the t
  values count each week once. 64 event weeks is a small sample.
- **Prices are last trades, not quotes.** Tickets pay $0.02 a share over them. Real spreads on cheap options are
  often wider, so the real results would be somewhat worse.
- **The causes come from news sites,** found by web searches, one source per event. 13 of 126 are marked low
  confidence. Check a row's source in `research/spike_catalysts.csv` before quoting it.
- Big surprises are measured against the near-the-money options' implied volatility for each stock-week (6.2% of
  weeks). `OPTION_SPIKES.md` counts per contract with each contract's own volatility (7.0%), so its number differs.

## Verdict

The big wins come from surprises: news nobody had a date for, or a known date with an unknown outcome. The usual
warning signs either didn't help or pointed the wrong way. When everyone expects action, the options already charge
for it. There's no tradeable rule here; it's research-only (`spike_causes` in the register).

**One idea for later, not a finding:** options look overpriced in Fed and election weeks, so *selling* them then
might pay. That's a different strategy with crash risk, tested on only about 25 such weeks. It would need its own test
fixed in advance. The options-selling study (`OPTIONS_SELLING.md`) found the premium sellers collect is mostly payment
for crash risk.
