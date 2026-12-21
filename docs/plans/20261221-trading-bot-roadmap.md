# Trading Bot Roadmap (2027)

## Goal

Grow this research platform into a trading bot for Bybit USDT perpetuals that is backtested honestly
and trades through the API on testnet/demo. The project is a portfolio for developer and quant roles
at trading firms, so the focus is on what those roles check: a correct backtester, robust order
execution, risk control and statistically careful research.

**Rule:** no real money until a strategy shows a statistically supported edge out of sample and on
demo (see #18 and #32).

## Architecture

One repository, separate modules:

| Module | Role |
| --- | --- |
| `mlcore/` | Existing ML research: datasets, features, models, walk-forward evaluation. Becomes a signal source. |
| `engine/` | Plain Python, no Django: data feeds, event-driven backtester, strategies, risk, execution adapters. |
| `trading/` | Django app: trading dashboard, event journal storage, controls, alerts. |
| `rust/` (M8) | Rust crate built with maturin: L2 orderbook and matching simulator, used from `engine` via PyO3. |

Backtest and live/demo runs share the same strategy and risk code; only the data feed and the
execution adapter differ.

## Milestones

Milestones run one after another, Monday to Sunday. GitHub milestones only hold the due date; the
start date is in each milestone's description.

| Milestone | Start | Due | Weeks | Issues |
| --- | --- | --- | --- | --- |
| M1 Bybit data | 2027-01-04 | 2027-01-31 | 4 | #1–#6 |
| M2 Event-driven backtester | 2027-02-01 | 2027-03-28 | 8 | #7–#13 |
| M3 Strategies and research | 2027-03-29 | 2027-05-02 | 5 | #14–#19, #45–#49 |
| M4 Risk management | 2027-05-03 | 2027-05-23 | 3 | #20–#22 |
| M5 Execution on Bybit demo | 2027-05-24 | 2027-07-18 | 8 | #23–#27 |
| M6 Trading dashboard | 2027-07-19 | 2027-08-15 | 4 | #28–#30 |
| M7 Live demo operations | 2027-08-16 | 2027-09-26 | 6 | #31–#32 |
| M8 Rust hot path | 2027-09-27 | 2027-11-07 | 6 | #33 |
| M9 Microstructure research | 2027-11-08 | 2027-12-05 | 4 | #34 |
| M10 Portfolio and interviews | 2027-12-06 | 2027-12-31 | 4 | write-ups, README, interview preparation |

Two things overlap on purpose:

- strategy screening (#45, #46 and the hypothesis cards of #15, #16, #48) starts 2027-02-01, in
  parallel with M2; M3 itself is full validation and the decision gate;
- the demo bot starts at the end of M5 and keeps running through M6-M8, so M7 has 4-8 weeks of live
  results.

Tracks after the shared core (M1–M5):

- developer track: execution reliability (#24, #25), operations (#31), Rust hot path (#33);
- quant track: overfitting controls (#18), live vs backtest (#32), microstructure (#34).

## Strategy research

Strategy research follows `docs/research/strategy-research-process.md`: hypothesis cards, a trial log
and a hidden lockbox period, a funnel from vectorized screening to demo trading, and strict success
criteria. It starts in February 2027 in parallel with M2 (#45, #46) and ends with the M3 decision gate
(#49). First wave of families: trend (#15), cross-sectional (#48), funding (#16).

## Learning

Each milestone has a learning issue (label `learning`) with Required and Optional courses, tick boxes
and a self-check. The list comes from a Quant Researcher / Quant Developer roadmap, plus Rust shared with
a separate work learning plan (M8) and quant interview books (M3, M10). Keep at most three courses active
at a time. Agents check the Required list before starting a milestone: see `AGENTS.md`, "Learning gates".

## Reused from the research platform

- frozen dataset with SHA256 manifest (`scripts/`, `docs/real_data_dataset_manifest.md`) for #3;
- `SplitService(gap=...)` and walk-forward with a purge gap (`mlcore/training/split_service.py`,
  `mlcore/evaluation/walk_forward.py`) for #17;
- trained `mlcore` models as signals for #19.
