# Strategy Research Process

How trading strategies are found, tested and accepted. The rules are fixed before any result is seen;
changing them after looking at results is not allowed.

## When

| Stage | Period | Work |
| --- | --- | --- |
| A. Ideas and screening | 2027-02-01 to 2027-03-28, in parallel with M2 | hypothesis cards, vectorized screening on bars (#46) |
| B. Honest validation | M3, 2027-03-29 to 2027-05-02 | event-driven backtest, walk-forward (#17), robustness (#47), deflated Sharpe and PBO (#18), lockbox |
| C. Forward test | from 2027-07-18 (end of M5) through M7 | 4-8 weeks on Bybit demo, live vs backtest (#32) |
| D. Microstructure | M9, 2027-11-08 to 2027-12-05 | orderbook strategies on tick data recorded since M1 (#4) |

The bot runs at minute-to-hour frequency. Latency-sensitive HFT is out of reach through the public
Bybit API from a home server; HFT skills are shown by the engine, the Rust hot path and the
market-making simulation, not by strategy profits.

## First wave of strategy families

| Family | Issue | Why there might be an edge |
| --- | --- | --- |
| Trend: time-series momentum, trend-pullback | #15 | documented momentum in futures and crypto; slow information diffusion, herding |
| Cross-sectional: long/short momentum and reversal | #48 | relative strength persists or reverses across coins; market-neutral |
| Funding: carry and crowded positioning | #16 | perpetual funding pays one side; extreme funding marks crowded trades |

Second wave, only after the M3 decision gate: short-horizon mean reversion and volatility breakout,
open interest and liquidation events, mlcore models as a filter over a working family (#19).

## Funnel

| Level | What | Kill rule |
| --- | --- | --- |
| L0 | Hypothesis card in `docs/research/hypotheses/H-xxx.md` (template: `_template.md`) | no economic rationale -> not tested |
| L1 | Vectorized screening with fees, spread and funding (#46) | negative net Sharpe over the research period |
| L2 | Event-driven backtest with the fill model and position sizing | net result changes sign vs L1 |
| L3 | Walk-forward with purge gap (#17), robustness suite (#47), deflated Sharpe and PBO (#18) | fails any success criterion below |
| L4 | Lockbox period, once | fails the criteria on the lockbox |
| L5 | Demo forward test (M5-M7) and implementation shortfall report (#32) | live results outside the backtest's bootstrap range |

## Success criteria

A strategy is accepted only if all hold, out of sample and after fees, spread and funding:

- Sharpe ratio > 1.0 (annualized over 365 days);
- deflated Sharpe ratio > 0.95, using the number of trials from the trial log;
- at least 150 trades;
- profitable on most symbols of the universe and in both halves of the period;
- parameters on a plateau: neighbouring parameter values keep Sharpe > 0.5;
- still profitable with fees doubled;
- beats random entries with the same holding time and buy-and-hold.

## Data rules

- **Lockbox:** the last 6 months of every frozen dataset are hidden from research. Loading them needs
  an explicit flag and is logged. Each surviving hypothesis is evaluated on the lockbox exactly once.
- **Trial log:** every evaluated parameter set is recorded (hypothesis, parameters, data range,
  metrics). Deflated Sharpe uses this count.
- **Universe:** symbols are chosen per period by turnover and history length, so delisted or new coins
  do not bias the results.

## Decision gate (end of M3, #49)

- **Go:** surviving hypotheses move to demo trading (M5-M7).
- **No go:** no further parameter search on failed ideas; the focus moves to execution, the Rust hot
  path and microstructure research. A negative result reached by these rules is reported as a result.

The decision and the table of all hypotheses go to `docs/research/m3-decision.md`.
