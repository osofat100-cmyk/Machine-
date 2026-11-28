# Development results (data up to 17 Aug 2026 only)

Made by `python3 pro/evaluate.py`. Every line started with $1,000. Cash earns nothing.

## E1. After-publication test: 2025-03-20 to 2026-08-17

| Line | Ends at | Growth a year | Volatility | Sharpe | Worst fall |
|---|---|---|---|---|---|
| Pro | $1,088.52 | +6.2% | 9.6% | 0.67 | -7.5% |
| Holding Bitcoin | $742.16 | -19.0% | 41.5% | -0.30 | -53.1% |
| Holding SPY (with dividends) | $1,394.40 | +26.5% | 17.6% | 1.42 | -13.7% |
| Holding the 20 picked coins | $539.36 | -35.4% | 57.7% | -0.47 | -66.2% |

- Pro was invested 62% of the time-weighted account on average and paid $9.23 in costs.
- 95% range of Pro's Sharpe ratio (stationary bootstrap): -0.76 to 2.14.
- Random-timing test (1,000 shifts): Pro's positions earned +7.4% a year before costs; the same positions at shifted dates typically earned +13.3%. p = 0.958 (profit), 0.847 (Sharpe).

## E2. Long history: 2016-01-01 to 2026-08-17

| Line | Ends at | Growth a year | Volatility | Sharpe | Worst fall |
|---|---|---|---|---|---|
| Pro | $3,580.99 | +12.7% | 10.3% | 1.22 | -16.7% |
| Holding Bitcoin | $149,688.58 | +60.1% | 66.1% | 1.05 | -83.4% |
| Holding SPY (with dividends) | $4,569.06 | +15.4% | 17.8% | 0.89 | -33.7% |

- Pro was invested 62% of the time-weighted account on average and paid $119.48 in costs.
- 95% range of Pro's Sharpe ratio (stationary bootstrap): 0.56 to 1.90.
- Random-timing test (1,000 shifts): Pro's positions earned +14.0% a year before costs; the same positions at shifted dates typically earned +15.3%. p = 0.668 (profit), 0.034 (Sharpe).

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Pro | +3.0% | +26.2% | -2.3% | +15.8% | +19.5% | +38.9% | -13.6% | +23.1% | +32.4% | +2.4% | +1.8% |
- 95% range of growth a year: +5.3% to +20.3%. Probability the true Sharpe is above zero: 100.0%.

## E3. Sensitivity, long history: 2016-01-01 to 2026-08-17

Shown for information. None of these was used to choose settings.

| Change | Ends at | Growth a year | Volatility | Sharpe | Worst fall | Costs paid |
|---|---|---|---|---|---|---|
| as planned (cost 0.05%) | $3,580.99 | +12.7% | 10.3% | 1.22 | -16.7% | $119.48 |
| cost 0.00% per trade | $3,788.72 | +13.3% | 10.3% | 1.27 | -16.2% | $0.00 |
| cost 0.10% per trade | $3,383.16 | +12.1% | 10.3% | 1.17 | -17.1% | $230.70 |
| cost 0.25% per trade | $2,849.96 | +10.3% | 10.3% | 1.01 | -19.4% | $519.38 |
| cost 0.50% per trade | $2,150.59 | +7.5% | 10.3% | 0.75 | -24.7% | $878.91 |
| cost 1.00% per trade | $1,223.60 | +1.9% | 10.3% | 0.24 | -34.3% | $1,278.10 |
| coins program only | $2,132.26 | +7.4% | 6.6% | 1.11 | -10.4% | $29.70 |
| stock program only | $1,791.71 | +5.6% | 7.2% | 0.80 | -10.3% | $53.35 |
| Bitcoin only, whole account (paper Table 1) | $11,791.21 | +26.1% | 16.6% | 1.48 | -19.0% | $266.00 |
| 5 coins | $4,238.79 | +14.5% | 11.7% | 1.22 | -20.8% | $153.41 |
| 10 coins | $3,662.16 | +13.0% | 10.7% | 1.19 | -18.4% | $129.58 |
| 30 coins | $3,511.20 | +12.5% | 9.8% | 1.25 | -16.6% | $113.96 |
| no 20% band | $3,695.34 | +13.1% | 10.5% | 1.22 | -17.1% | $142.78 |
| decisions one day late | $3,602.09 | +12.8% | 10.5% | 1.20 | -18.1% | $115.34 |
| short rules only (5-30 days) | $4,356.00 | +14.8% | 11.0% | 1.31 | -18.8% | $190.98 |
| long rules only (60-360 days) | $3,011.86 | +10.9% | 10.2% | 1.07 | -15.8% | $80.05 |

## E3. Sensitivity, after publication: 2025-03-20 to 2026-08-17

Shown for information. None of these was used to choose settings.

| Change | Ends at | Growth a year | Volatility | Sharpe | Worst fall | Costs paid |
|---|---|---|---|---|---|---|
| as planned (cost 0.05%) | $1,088.52 | +6.2% | 9.6% | 0.67 | -7.5% | $9.23 |
| cost 0.00% per trade | $1,097.93 | +6.8% | 9.6% | 0.74 | -7.2% | $0.00 |
| cost 0.10% per trade | $1,079.04 | +5.5% | 9.6% | 0.61 | -7.9% | $18.38 |
| cost 0.25% per trade | $1,051.08 | +3.6% | 9.6% | 0.42 | -8.9% | $45.31 |
| cost 0.50% per trade | $1,006.26 | +0.4% | 9.6% | 0.09 | -10.5% | $88.52 |
| cost 1.00% per trade | $922.68 | -5.5% | 9.7% | -0.54 | -14.6% | $168.88 |
| coins program only | $980.54 | -1.4% | 5.0% | -0.25 | -7.0% | $3.48 |
| stock program only | $1,105.53 | +7.4% | 7.1% | 1.03 | -4.6% | $5.64 |
| Bitcoin only, whole account (paper Table 1) | $944.47 | -4.0% | 10.0% | -0.35 | -15.3% | $7.12 |
| 5 coins | $1,106.82 | +7.4% | 11.0% | 0.71 | -9.2% | $10.73 |
| 10 coins | $1,084.77 | +5.9% | 10.0% | 0.63 | -7.7% | $9.91 |
| 30 coins | $1,086.29 | +6.0% | 9.3% | 0.68 | -6.9% | $8.65 |
| no 20% band | $1,091.03 | +6.4% | 9.8% | 0.68 | -8.0% | $10.67 |
| decisions one day late | $1,080.81 | +5.7% | 9.7% | 0.62 | -8.2% | $8.91 |
| short rules only (5-30 days) | $1,081.23 | +5.7% | 10.4% | 0.58 | -9.5% | $13.26 |
| long rules only (60-360 days) | $1,091.73 | +6.4% | 9.3% | 0.71 | -5.8% | $6.15 |
