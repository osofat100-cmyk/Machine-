# Development results (data up to 17 Aug 2026 only)

Made by `python3 pro/evaluate.py`. Every line started with $1,000. Cash earns nothing.

## E1. After-publication test: 2025-03-20 to 2026-08-17

| Line | Ends at | Growth a year | Volatility | Sharpe | Worst fall |
|---|---|---|---|---|---|
| Pro | $1,087.92 | +6.1% | 9.6% | 0.67 | -7.6% |
| Holding Bitcoin | $742.16 | -19.0% | 41.5% | -0.30 | -53.1% |
| Holding SPY (with dividends) | $1,394.40 | +26.5% | 17.6% | 1.42 | -13.7% |
| Holding the 20 picked coins | $539.36 | -35.4% | 57.7% | -0.47 | -66.2% |

- Pro was invested 62% of the time-weighted account on average and paid $9.30 in costs.
- 95% range of Pro's Sharpe ratio (stationary bootstrap): -0.76 to 2.13.
- Random-timing test (1,000 shifts): Pro's positions earned +7.3% a year before costs; the same positions at shifted dates typically earned +13.3%. p = 0.958 (profit), 0.850 (Sharpe).

## E2. Long history: 2016-01-01 to 2026-08-17

| Line | Ends at | Growth a year | Volatility | Sharpe | Worst fall |
|---|---|---|---|---|---|
| Pro | $3,571.14 | +12.7% | 10.3% | 1.22 | -16.6% |
| Holding Bitcoin | $149,688.58 | +60.1% | 66.1% | 1.05 | -83.4% |
| Holding SPY (with dividends) | $4,569.06 | +15.4% | 17.8% | 0.89 | -33.7% |

- Pro was invested 62% of the time-weighted account on average and paid $119.98 in costs.
- 95% range of Pro's Sharpe ratio (stationary bootstrap): 0.56 to 1.90.
- Random-timing test (1,000 shifts): Pro's positions earned +14.0% a year before costs; the same positions at shifted dates typically earned +15.3%. p = 0.668 (profit), 0.034 (Sharpe).

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Pro | +3.1% | +26.1% | -2.3% | +15.7% | +19.3% | +38.8% | -13.6% | +23.0% | +32.5% | +2.3% | +1.8% |
- 95% range of growth a year: +5.3% to +20.3%. Probability the true Sharpe is above zero: 100.0%.

## E3. Sensitivity, long history: 2016-01-01 to 2026-08-17

Shown for information. None of these was used to choose settings.

| Change | Ends at | Growth a year | Volatility | Sharpe | Worst fall | Costs paid |
|---|---|---|---|---|---|---|
| as planned (cost 0.05%) | $3,571.14 | +12.7% | 10.3% | 1.22 | -16.6% | $119.98 |
| cost 0.00% per trade | $3,782.54 | +13.3% | 10.3% | 1.27 | -16.2% | $0.00 |
| cost 0.10% per trade | $3,372.71 | +12.1% | 10.3% | 1.17 | -17.1% | $231.64 |
| cost 0.25% per trade | $2,843.16 | +10.3% | 10.3% | 1.01 | -19.4% | $522.17 |
| cost 0.50% per trade | $2,143.84 | +7.4% | 10.3% | 0.75 | -24.7% | $883.72 |
| cost 1.00% per trade | $1,220.03 | +1.9% | 10.3% | 0.23 | -34.5% | $1,286.69 |
| coins program only | $2,136.17 | +7.4% | 6.6% | 1.12 | -10.4% | $30.31 |
| stock program only | $1,791.71 | +5.6% | 7.2% | 0.80 | -10.3% | $53.35 |
| Bitcoin only, whole account (paper Table 1) | $11,788.81 | +26.1% | 16.6% | 1.48 | -19.0% | $265.96 |
| 5 coins | $4,268.59 | +14.6% | 11.7% | 1.23 | -20.6% | $155.22 |
| 10 coins | $3,658.36 | +13.0% | 10.7% | 1.19 | -18.4% | $130.40 |
| 30 coins | $3,521.29 | +12.6% | 9.8% | 1.25 | -16.6% | $115.00 |
| no 20% band | $3,703.36 | +13.1% | 10.5% | 1.23 | -17.1% | $143.68 |
| decisions one day late | $3,615.77 | +12.8% | 10.5% | 1.20 | -18.2% | $116.27 |
| short rules only (5-30 days) | $4,364.21 | +14.9% | 11.0% | 1.32 | -18.7% | $192.50 |
| long rules only (60-360 days) | $3,021.54 | +11.0% | 10.2% | 1.07 | -15.9% | $80.58 |

## E3. Sensitivity, after publication: 2025-03-20 to 2026-08-17

Shown for information. None of these was used to choose settings.

| Change | Ends at | Growth a year | Volatility | Sharpe | Worst fall | Costs paid |
|---|---|---|---|---|---|---|
| as planned (cost 0.05%) | $1,087.92 | +6.1% | 9.6% | 0.67 | -7.6% | $9.30 |
| cost 0.00% per trade | $1,097.40 | +6.8% | 9.6% | 0.73 | -7.2% | $0.00 |
| cost 0.10% per trade | $1,078.49 | +5.5% | 9.6% | 0.61 | -7.9% | $18.51 |
| cost 0.25% per trade | $1,050.33 | +3.5% | 9.6% | 0.41 | -8.9% | $45.63 |
| cost 0.50% per trade | $1,005.23 | +0.4% | 9.6% | 0.09 | -10.6% | $89.13 |
| cost 1.00% per trade | $921.17 | -5.6% | 9.7% | -0.55 | -14.7% | $170.04 |
| coins program only | $980.92 | -1.4% | 5.0% | -0.25 | -7.0% | $3.55 |
| stock program only | $1,105.53 | +7.4% | 7.1% | 1.03 | -4.6% | $5.64 |
| Bitcoin only, whole account (paper Table 1) | $944.47 | -4.0% | 10.0% | -0.35 | -15.3% | $7.12 |
| 5 coins | $1,105.12 | +7.3% | 11.0% | 0.70 | -9.2% | $10.72 |
| 10 coins | $1,084.01 | +5.9% | 10.0% | 0.62 | -7.7% | $10.00 |
| 30 coins | $1,086.19 | +6.0% | 9.3% | 0.68 | -6.9% | $8.72 |
| no 20% band | $1,090.62 | +6.3% | 9.8% | 0.67 | -8.0% | $10.73 |
| decisions one day late | $1,082.64 | +5.8% | 9.7% | 0.63 | -8.1% | $9.01 |
| short rules only (5-30 days) | $1,080.14 | +5.6% | 10.4% | 0.57 | -9.6% | $13.35 |
| long rules only (60-360 days) | $1,092.23 | +6.4% | 9.3% | 0.72 | -5.8% | $6.19 |
