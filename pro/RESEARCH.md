# Research behind the professional-grade trader

Written 28 Nov 2026, before any code was run. Every number the trader uses comes from a published paper listed
here; none was chosen by looking at our own test results. "Read in full" means the paper's PDF was read for this
note; "summary only" means only the abstract or a search summary was available.

## Short version

- The only trading style with a long real-money record is **trend following**: hold what is going up, step out of
  what is going down. It is modest (about 4% a year over cash for the big funds) and its main gift is smaller
  falls, not bigger gains.
- **Buying dips** loses to simply holding in the largest test (196 rules, 60 years). Our AI teams were dip buyers.
- Professionals size each position by its **risk** (how much it swings), not by a fixed dollar amount, and they
  cut the size when swings get bigger.
- A complete, published rule set exists for crypto trend following (2025). We use it exactly as written.
- **AI language models have shown no trading skill** in any honest test (0 of 91 runs). Their proven use is
  reading text, which this trader does not need. So no AI makes decisions here.
- Published results shrink after publication (about half). Costs for small crypto accounts can be 10 times higher
  than our test assumes. Both are tested, not assumed away.

## 1. Trend following has the evidence; dip buying does not

| Finding | Source |
|---|---|
| Sign of the past 12-month return predicts the next month in each of 58 futures markets. Positions are sized to equal risk (40% volatility each; "the choice of 40% is inconsequential"). Volatility is an exponentially weighted average of squared daily returns, centre of mass 60 days. Losses come at sharp reversals, such as the end of a crisis. | Moskowitz, Ooi & Pedersen, *Journal of Financial Economics*, 2012. Read in full. [PDF](https://fairmodel.econ.yale.edu/ec439/jpde.pdf) |
| An equal mix of 1-month, 3-month and 12-month trend signals in 67 markets was profitable in every decade from 1880 to 2016. Each position is sized to the same risk and the whole portfolio is scaled to 10% yearly volatility. Trend following does well in slow bear markets (the average big fall took 15 months) and "may not perform well in bear markets that occur very rapidly, such as the 1987 stock market crash". | Hurst, Ooi & Pedersen, *Journal of Portfolio Management*, Fall 2017. Read in full. [PDF](https://fairmodel.econ.yale.edu/ec439/hurst.pdf) |
| Real money: the ten largest trend funds earned 4.0% a year over cash, Sharpe 0.30, from 2000 to Sep 2025, with 16 falls of more than 10%. | SG Trend Index via AQR, Dec 2025, and Cambridge Associates; see `reports/Automated stock trading bots.md` |
| 196 buy-the-dip rules on the S&P 500, 1965-2025: more than 60% did worse than holding; none passed the test adjusted for trying 196 ideas. | AQR, "Hold the Dip", Dec 2025; see `reports/Automated stock trading bots.md` |
| Holding an asset only while it is above its 10-month average: after publication the risk control survived, the return about halved. | Faber, *Journal of Wealth Management*, 2007 ([summary](https://alphaarchitect.com/2014/09/are-uber-simple-asset-allocation-systems-robust/)); post-publication check in `reports/Automated stock trading bots.md` |

## 2. Trends in crypto

| Finding | Source |
|---|---|
| Bitcoin's daily return predicts its return 1, 3, 5 and 6 days ahead, and its weekly return predicts 1 to 4 weeks ahead. | Liu & Tsyvinski, NBER 24877 (2018), published in *Review of Financial Studies*, 2021. Read in full. [NBER](https://nber.org/papers/w24877) |
| Ratios of price to its moving average forecast Bitcoin returns in and out of sample, and trading on them beats buy-and-hold on Sharpe ratio. | Detzel, Liu, Strauss, Zhou & Zhu, *Financial Management*, March 2021. Summary only. [RePEc](https://ideas.repec.org/a/bla/finmgt/v50y2021i1p107-137.html) |
| **The rule set we use.** A mix of nine trend rules per coin (highest close of the last 5, 10, 20, 30, 60, 90, 150, 250 or 360 days to enter; a rising stop at the middle of that range to exit). Each position is sized to 25% yearly volatility, measured over 90 days. The top 20 most liquid coins get equal slices of the capital. Positions are only resized when they are more than 20% off target. On a survivorship-free dataset, Jan 2015 - Mar 2025, after 0.10% costs: 18% a year, 9% volatility, Sharpe 1.57, worst fall 11%. Bitcoin alone: Sharpe 1.58, worst fall 19% against more than 80% for holding. Short rules (5-30 days) were best but are hit hardest by costs. | Zarattini, Pagani & Barbon, "Catching Crypto Trends", Swiss Finance Institute Research Paper 25-80, 2025. Read in full. [PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf) |
| With realistic costs, time-series momentum in crypto stays strong and cross-sectional momentum (ranking coins against each other) is weak; the trend effect is concentrated in bull markets. | Han, Kang & Ryu. Summary only. [PDF](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf) |
| A re-test of a published crypto trend factor finds its results "depend materially on implementation rules and the asset universe". | Pang & Wang, arXiv 2611.01951, Nov 2026. Summary only. [arXiv](https://arxiv.org/pdf/2611.01951) |

Caveats on the rule set: it is a working paper, not peer reviewed; the authors' firm sells trading research; its
numbers are a backtest that ends in March 2025. Everything after March 2025 is new data for these rules, which is
what our development test uses.

## 3. Sizing by risk

| Finding | Source |
|---|---|
| Scaling a position by (target volatility / recent volatility) raised the Sharpe ratio of US stocks from 0.40 to 0.48-0.51 over 1927-2017 and made the worst months less bad. Target 10% a year; volatility from exponentially weighted squared daily returns (20-day half-life in the main results), known a day ahead; 270 days of warm-up. It did **not** help bonds, currencies or commodities. | Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert, *Journal of Portfolio Management*, Fall 2018. Read in full. [PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf) |
| Counter-evidence: across 103 stock portfolios, volatility-managed versions won in 53 and lost in 50, and real-time versions generally did not beat the unmanaged ones. | Cederburg, O'Doherty, Wang & Yan, *Journal of Financial Economics*, 2020. Summary only. [RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117) |
| Splitting money equally (1/N) was not consistently beaten by any of 14 optimised methods, because optimisers need far more data than exists. | DeMiguel, Garlappi & Uppal, *Review of Financial Studies*, 2009. Summary only. [RePEc](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html) |
| A stop-loss lowers the expected return if prices are a random walk and can help only if prices trend. | Kaminski & Lo, *Journal of Financial Markets*, 2014. Summary only. [MIT](https://dspace.mit.edu/handle/1721.1/114876) |

What we take from this: size by risk because it steadies the ride and trims the worst falls, not because it adds
return. Use equal slices, not an optimiser. Use stops only as part of a trend rule.

## 4. Costs

- The crypto paper tests 0.10%, 0.25% and 0.50% per trade and says large-exchange Bitcoin costs are "generally
  below 5 bps" (0.05%). Its 20% no-trade band won back about 1% a year at 0.50% costs.
- Entry-level fees for a small account in 2026 are far higher than our test server's 0.05%: Kraken Pro lists
  -0.02% to 0.80% depending on volume ([Kraken Support, 5 Sep 2026, via](https://www.dextools.io/tutorials/binance-vs-coinbase-vs-kraken-best-exchange-comparison-2026));
  Binance's base rate is 0.10%; Coinbase Advanced entry tiers are quoted between 0.6% and 1.2%
  ([comparison, 2026](https://dailycoin.com/fees-trading-crypto/)). The sources disagree with each other.
- So the development test is repeated at 0.10%, 0.25%, 0.50% and 1.00% per trade.

## 5. How results fool people, and the checks that answer it

| Risk | Check we use | Source |
|---|---|---|
| Trying many settings and keeping the best | One rule set, taken from papers, fixed before testing. Variations are run only to show sensitivity and are never selected. | Bailey, Borwein, López de Prado & Zhu: 45 tried settings can fool a 5-year backtest; Harvey, Liu & Zhu: demand t above 3. Both in `reports/Automated stock trading bots.md` |
| Published edges fade | Expect about half of the published Sharpe ratio; test on data after the paper's sample ends. | McLean & Pontiff: 58% decay after publication (same report) |
| Using tomorrow's data by accident | The trader only ever sees data handed out step by step; a test changes the future and checks that past decisions do not change. | |
| Coins that died are missing from the list | Stated openly; Bitcoin-only results are shown beside the 20-coin results because Bitcoin needs no selection. | The crypto paper uses a survivorship-free dataset; ours cannot. |
| Luck | Confidence ranges by resampling blocks of days (stationary bootstrap), and a random-timing test: the same positions shifted to random dates. This is the Monte Carlo idea from the Feynman-Kac video, used the way banks use it: to measure uncertainty, not to predict. | Ledoit & Wolf, *Journal of Empirical Finance*, 2008 ([RePEc](https://econpapers.repec.org/RePEc:eee:empfin:v:15:y:2008:i:5:p:850-859)); random-entry tests ([note](https://www.luxalgo.com/library/concept/randomization-tests/)) |
| A backtest predicts risk better than return | Judge the sealed run mainly on its falls, not on its profit. | Quantopian study of 888 algorithms: backtest Sharpe explained 1-2% of live results, volatility 67% (same report) |

## 6. Where AI fits

From `reports/AI trading agent patterns.md` (30+ sources, 2024 - Nov 2026): 0 of 91 AI trading runs showed real
skill; results follow the market's direction, not the model; removing the news changed returns by -0.3 points
(range -3.4 to +2.7). From `reports/Automated stock trading bots.md`: the one strong result for language models is
reading company headlines for thousands of small stocks, it needs short selling, and it disappears at 0.20% costs.

This trader holds large coins and one index fund, so that use does not apply. The rules are arithmetic, and
arithmetic is done by code. No AI model takes part in its decisions. An AI news screen could be tested later as a
separate arm against a random screen, forward in time only, because a model may remember the past.
