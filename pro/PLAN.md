# Plan: the professional-grade trader ("Pro")

Written 28 Nov 2026 and committed **before** the trader is run on the sealed test period. The research behind
every rule is in `pro/RESEARCH.md`. Practice money only: a $1,000 virtual account, no real orders.

## What it is, in plain words

- It follows trends. It holds a coin or the stock index fund only while that one is in an uptrend by published
  rules, and moves that money to cash when its trend breaks. This is how it sells near a top without knowing where
  the top is: it does not guess the peak, it leaves after the fall has started.
- It sizes by risk. Calm holdings get more money, wild ones less, and when swings grow it holds less.
- It trades only large, liquid coins and one stock index fund (SPY).
- No AI model makes decisions. Code does arithmetic on prices.

## Honest limits, stated up front

1. **The test period has been looked at.** We already know 25 Aug - 23 Nov 2026 went up, then down, which suits a
   trend follower. So that period is a demonstration, not proof. The cleaner evidence is the development test on
   data after the rule set's own sample ended (20 Mar 2025 - 17 Aug 2026), plus the papers themselves.
2. **The coin list has survivorship in it.** The 100 candidate coins are the largest as of Nov 2026, so coins that
   died earlier are missing. Bitcoin-only results are reported next to the 20-coin results for that reason.
3. **Costs.** The server charges 0.05% per trade. A small real account can pay 0.1% to 1%. Development results are
   shown at 0.10%, 0.25%, 0.50% and 1.00% too.
4. **Published edges fade.** Expect roughly half of the published Sharpe ratio.
5. **Three months cannot prove skill.** The sealed run is judged mainly on how far it falls from its own peak.

## The rules (all numbers from the papers; none tuned here)

### Data clocks
- A coin's day is a UTC day; its daily close is the last price before 24:00 UTC.
- SPY's day is a New York session; its daily close is the 16:00 close. For trend signals SPY's history is
  dividend-adjusted and rescaled so its last value before the test equals the unadjusted close (uses only
  dividends already paid).

### Crypto program - Zarattini, Pagani & Barbon (2025), sections 4 and 7
For each coin and each look-back n in {5, 10, 20, 30, 60, 90, 150, 250, 360} days, at the end of day t:
- Up = highest close of the last n days (including today), Down = lowest, Mid = (Up + Down) / 2.
- Position rule: if today's close equals Up, the rule is **in** (1). Otherwise, if it was in and today's close is
  at or below its stop, it is **out** (0). Otherwise it keeps yesterday's state.
- Stop: when a rule goes in, its stop for the next day is today's Mid. Each day after, the stop for the next day
  is the larger of the current stop and today's Mid. It never moves down.
- Volatility sigma = standard deviation of the last 90 daily returns x sqrt(365). No position without 90 returns.
- Weight of rule n = min(25% / sigma, 200%) x position. The coin's "Combo" = average of the nine rule weights.
- Each coin in the month's universe gets 1/20 of the account: target weight = Combo / 20.

Universe (section 7.1), chosen at each month end from the 100 candidates using data up to that day:
listed at least 365 days; median daily dollar volume over the last 30 days at least $2 million; keep the 20 with
the highest median volume. During the month a coin is dropped if its 30-day median volume falls below $1 million
or its median daily absolute price change over 30 days is below 0.5%.
- In the sealed run the server hands out no volume, so the universe picked on **31 Jul 2026** is kept for the whole
  run and only the price-change part of the drop rule is applied. (Deviation from the paper, forced by the data.)

### Stock program - signals from Hurst, Ooi & Pedersen (2017), sizing from Harvey et al. (2018)
- Three signals on SPY: is its return over the last 21, 63 and 252 sessions above the T-bill return over the same
  sessions? Score = the share of the three that say yes (0, 1/3, 2/3 or 1). Long or flat only; no shorting.
- Volatility sigma = sqrt(252 x exponentially weighted average of squared daily returns), half-life 20 sessions,
  zero mean, at least 270 sessions of history.
- Target weight = score x min(1, 10% / sigma).
- T-bill rate: Yahoo ^IRX. In the sealed run the last value before 18 Aug 2026 is held fixed.

### Putting the two together
- Both programs are sized on the whole account. If all targets add up to more than 100%, every target is scaled
  down by the same factor. The account never borrows. Cash earns nothing (the server pays none).

### Trading
- Decisions are made once a day, after the UTC day's close, plus once at the start of the run. Orders fill at the
  next open (coins: the next hour's open; SPY: the next session's open) at 0.05% per side.
- A position is traded to its target at once when its signal changes (a rule goes in or out, the SPY score
  changes, a coin leaves the universe). Otherwise it is resized only when it is more than 20% away from target
  (|current - target| > 0.20 x target), as in the crypto paper's section 5.1.
- A SPY order waits for the market to open; a newer decision replaces it.
- Trades under $1 are skipped (the server refuses them).

## What is built (all new, in `pro/`)

| File | Purpose |
|---|---|
| `fetch_dev.py` | Development data from Yahoo, ending 17 Aug 2026 |
| `strategy.py` | The rules above as pure functions of past daily data |
| `account.py` | Account arithmetic shared by both simulators (fills, costs, no borrowing) |
| `backtest.py` | Fast daily simulator for the development years, plus the paper's own accounting for the replication check |
| `harness.py` | Runs the same rules against `mixed/hourly_server.py`, hour by hour |
| `evaluate.py` | Statistics, robustness table, charts |
| `tests/` | Automatic checks |

Changes to `mixed/hourly_server.py` (additions only; old behaviour unchanged, checked by re-running
`mixed/random_test.py` with a fixed seed before and after): a `FOLDER` setting so the same server can serve the
development data; `SELL` with a `fraction`; `BUY` with `add` to top up a holding.

## Checks that must pass before the sealed run

- **A1 Replication.** Bitcoin, 1 Jan 2015 - 19 Mar 2025, in the paper's own accounting and without costs, must
  reproduce the paper's Table 1 "Combo" row: Sharpe 1.58 within +/-0.20 and worst fall 19% within +/-6 points. If
  not, stop and find out why.
- **A2 Tests.** Hand-worked examples for every formula; a no-look-ahead test (changing all data after a day must
  not change any decision up to that day); the account must rebuild to the cent from its own trade list.
- **A3 Same answer two ways.** Over the development hourly window, the server harness and the daily simulator, fed
  the same daily closes, must produce the same target weights every day and final money within 0.5%.
- **A4 Independent review** of the code against this plan for look-ahead and accounting errors; fixes applied.
- **Lock.** `pro/locked.json` (settings, the 31 Jul 2026 coin list, development results) is committed. The harness
  refuses to run the sealed period without it, and refuses to run it twice.

## Evidence that will be reported, whatever it shows

- **E1 After-publication test:** 20 Mar 2025 - 17 Aug 2026, on data the paper never saw. Pro against holding
  Bitcoin, holding SPY, and holding the same 20 coins in equal parts.
- **E2 Long history:** from 2016, with yearly results, worst falls, 95% ranges by stationary bootstrap, and a
  random-timing test (the same positions shifted to 1,000 random dates).
- **E3 Sensitivity (never used to choose):** costs of 0, 0.05, 0.10, 0.25, 0.50, 1.00%; 5, 10 or 30 coins;
  Bitcoin only; no 20% band; short rules only and long rules only; a one-day delay.
- **E4 Sealed run, once:** 25 Aug - 23 Nov 2026 through the server. Day one to last day dollars, worst fall from
  own peak, time invested, costs paid; next to Team 1, Team 1b, the old 24-hour run, holding Bitcoin, holding SPY,
  the whole-market line and the 1,000 random traders, all at the same hours.

## What would count as success in the sealed run (written before running it)

- Its worst fall from its own peak is under 15%, and smaller than Team 1's and Bitcoin's over the same hours.
- It ends above Team 1, above holding Bitcoin, and above the typical random trader at the same hour.
- Neither of these is proof of skill. The verdict on skill comes from E1 and E2: the 95% range of the Sharpe ratio
  must lie above zero and the random-timing test must give p below 0.05. Otherwise the verdict is "no proven edge".

## Amendments (all made on 28 Nov 2026, before the sealed run, from development data only)

1. **Data hygiene.** Yahoo's daily data for smaller coins contains impossible values (prices of zero; one-day
   changes of 100x to 680,000x where a ticker was reused or re-denominated). The largest real one-day change among
   liquid coins in the development data is 5.3x. Rule added: a coin is not eligible if, in the last 365 days, any
   close was zero or negative or any one-day change was more than a factor of 10 either way. A missing day carries
   the previous close with zero volume.
2. **Month-end return in the sealed run.** In the paper a coin dropped by the daily rule is looked at again at the
   next monthly pick. The sealed run cannot re-pick (no volume), so at each month end the 31 Jul list is restored
   for coins whose data is clean, and the daily price-change rule continues from there.
3. **Missing hour.** If the server has no 23:00 hour on some day, that day is closed at the next hour instead.
4. **First trade.** The extra decision at the start is made at the first trading hour (25 Aug 00:00), so its orders
   fill at the 01:00 open, the same hour as the AI teams' first orders and the Bitcoin benchmark.
5. **Trade list.** Saved with dollar amounts and costs only, no prices.

After the independent review (A4), still before the sealed run. The review found no look-ahead and no accounting
error; these are its smaller points:

6. **Exit rule applied at once on a pick.** A coin that already fails the paper's exit rule on the day it is picked
   (or restored at a month end) is left out that same day. Before, it was bought and sold again a day later.
7. **Feed check.** A coin is left out when its daily history and the hourly prices are on different price grids
   (median difference of the two daily closes above 0.5% over the last 90 development days). This removes PEPE:
   Yahoo rounds its daily closes to one digit. The other 19 coins agree to within 0.02%. The slot stays empty.
8. **Once only.** The harness writes `pro/sealed_started.json` before its first request and refuses to start if
   that file exists; the sealed window is set in the code, not taken from the shell.
9. **Small fixes.** A signal change that needs less than $1 of trading is marked as handled; the first decision is
   made at the first trading hour even if 00:00 were missing; a BUY is never sent for a coin whose price is zero;
   a sale at a price of zero is booked the way the server books it.
10. **Stronger tests.** The no-look-ahead test uses three cut days and both ways of choosing coins; a new test
    works out by hand that an order fills at the next day's open.

Known and accepted: SPY's daily close is the last hourly bar the server shows for the session, so a session with
missing late bars would give a slightly early close.

## Order of work

1. Commit this plan and the research note.
2. Download development data; build and test the code.
3. Run A1 - A3, E1 - E3; independent review (A4); commit `locked.json`.
4. Run the sealed period once (E4); commit results and charts; report.
