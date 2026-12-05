# Research backlog

Ranked by expected gain times data readiness. Each improvement sprint (BRIEF.md section 7) takes the
highest item whose data is ready, tests it, and records the result in `research/LOG.md`.
Rules for every item: no ownership levels as inputs; never change an existing panel column (add new
ones); a new shadow version only if it passes the research gate on both untouched periods.

| # | Hypothesis | Why it might be alpha | Test | Data ready |
| --- | --- | --- | --- | --- |
| 1 | Rotation after European and cup matches is predictable | The model only sees league minutes; managers rotate after midweek games, and minutes multiply every other term | Add all-competition minutes and days of rest (olbauday/FPL-Core-Insights on GitHub, 2025/26 on) as new panel columns; walk-forward vs v1 | Now |
| 2 | Top-end calibration: learned models flatten the top, which hurts captaincy | v1 keeps the structural spread by learning residuals, but captain picks still differ | Captain-only metrics (top-1 and top-3 points per GW) for v1 vs live; a quantile or tail-weighted residual model as a new version | Now |
| 3 | Transfer flow adds nothing once FPL's own injury flags are known | If true, v1's flagged column double-counts, and a version with flags as inputs is cleaner | Point-in-time flags and flow from `history/` (collector, from 28 Nov 2026): does flow at brief time predict blanks among players with no flag? | About GW16 (needs 4 or more gameweeks of history) |
| 4 | Flow at brief time (36 hours out) is weaker than flow at the deadline | The backtest measured flow at the deadline; the brief sees it earlier | Same history files: rank correlation of blank prediction at each snapshot time | About GW16 |
| 5 | FPL's starting price is an unbiased prior the model underweights | Price had residual IC +0.058 (t 7.8). The starting price is FPL's own valuation, while price changes come from crowd transfers | New column: starting price only (now_cost minus cost_change_start); new version vs v1 | Now |
| 6 | Set-piece and penalty duty changes are underpriced | A new penalty taker is among the most valuable pieces of news | History of penalties and set-piece order (collector records it from 28 Nov 2026); event study on points after a change | Season end (few events) |
| 7 | Bookmaker odds, revisited | Sprint 1 (28 Nov) rejected them for player rankings, but the defender-only clean-sheet swap was positive in 3 of 4 periods (t up to 2.0) | Re-run `research/sprints/s01_odds.py` with more data; defender and keeper rankings only; brief-time odds from `history/` | GW19 |
| 8 | Never taking a hit beats the hit rule | Sprint 2 (1 Dec): never hitting was +0.14 pts/GW on realized points (t 0.6) but -0.19 once the end state is counted | Re-score `s02_decisions` windows on the shadow model's walk-forward xP as referee | GW19 (after `research.run`) |
| 9 | Unflagged early-off starts play 60+ next week far more often than flagged ones | Sprint 3 (5 Dec): 44% overall, but injured players are mixed in; if unflagged ones are ~80%, a flag-aware minutes rule is a real gain | Point-in-time flags from `history/` (collector, from 28 Nov 2026) joined to the s03 case | About GW18 (needs enough early-off cases) |
