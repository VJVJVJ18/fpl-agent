# Research log

One entry per improvement sprint: what was tested, the decisive numbers, the verdict.
Verdicts: ADDED (new shadow version), REJECTED, PARKED (promising, needs more data).

## Sprint 0, 28 Nov 2026: research lab and shadow v1

- Built the point-in-time panel (2023/24 to 2026/27), signal scan, walk-forward models and
  same-state decision tests. Full numbers: `research/REPORT.md`.
- Ownership in the live projection: no out-of-sample gain (top-11 picks -0.05 points per player
  per GW, t -0.7) and it tilted the top 40 toward template players. Removed from live xP.
- Transfer flow: among players the model rates 90%+ to play, the most-sold fifth blanked 24.7%
  of the time (8 to 15% for the rest) and scored 0.54 points below projection. The most-bought
  fifth scored exactly its projection.
- Overlay (stats + flow, learns the live model's errors): rank IC +0.040 (t 6.8) and +0.050
  (t 4.3) on the two untouched periods; same-state decisions +0.20 points per GW (90% -0.77 to
  +1.15). Verdict: ADDED as shadow v1, live from GW13.

## Sprint 1, 28 Nov 2026: bookmaker odds

Script: `research/sprints/s01_odds.py`. Pre-match market prices only (recorded near the
deadline); closing prices excluded because they carry post-deadline team news.

- Team level, goals conceded per team-match, log-likelihood (higher is better):

  | Season | Model | Market |
  | --- | --- | --- |
  | 2023/24 | -1.5607 | -1.5524 |
  | 2024/25 | -1.5141 | -1.4988 |
  | 2025/26 | -1.4633 | -1.4346 |
  | 2026/27 | -1.4248 | -1.4228 |

  The market is the better forecaster in every season.
- Player level, untouched periods, overlay + odds against v1: rank IC +0.002 (t 1.2) and -0.001
  (t -0.3); top-20 points -0.14 and -0.12. No gain: the model's xG-based team ratings are close
  enough to the market that player rankings barely move.
- Defender-only clean-sheet swap (market goals against in place of the model's): defender rank IC
  higher in 3 of 4 periods (t 1.5 to 2.0), top-5 defender points higher in 3 of 4. Below the bar.
- Verdict: REJECTED as a shadow version; defender swap PARKED (backlog item 8).

## Sprint 2, 1 Dec 2026: decision settings (free-transfer value and hit rule)

Script: `research/sprints/s02_decisions.py` (output `research/out/s02_decisions.csv`). Live settings:
FT value 1.5, hit only if the projected 3-GW gain after the -4 is 6+. Path-aware same-state test:
the live settings are replayed through 2023/24, 2024/25 and 2025/26 to get the state at every GW;
from the state at every 2nd GW (48 windows) each setting runs its own decisions for 6 GWs with the
live model's point-in-time xP. Score: realized points (auto-subs, minus hits) plus the projected
value of the end state (best no-hit plan from it), so banked transfers get credit.

| FT value | Hit bar | Realized pts/GW vs live (HAC t) | With end state (HAC t) | Windows changed | Hits per 6 GW |
| --- | --- | --- | --- | --- | --- |
| 0.5 | 6 | -0.02 (-0.6) | +0.03 (1.4) | 6/48 | 1.25 |
| 1.0 | 6 | -0.02 (-0.6) | +0.03 (1.4) | 6/48 | 1.25 |
| 1.5 | 6 (live) | 0 | 0 | 0/48 | 1.25 |
| 2.5 | 6 | -0.09 (-0.5) | +0.07 (0.4) | 15/48 | 1.21 |
| 1.5 | 4 | -0.20 (-0.9) | +0.02 (0.1) | 25/48 | 1.83 |
| 1.5 | 8 | -0.23 (-1.6) | -0.42 (-1.7) | 11/48 | 0.94 |
| 1.5 | never | +0.14 (0.6) | -0.19 (-0.6) | 30/48 | 0 |

- FT value is almost inert between 0.5 and 1.5: a 6-GW plan usually gains far more than 1.5 from
  using a transfer, so the roll decision rarely flips. 2.5 flips more and is no better.
- No hit bar beats 6 on either score. Never hitting was ahead on realized points in 2 of 3 seasons
  but behind once the end state is counted; the signs flip by season.
- Not done: scoring on the shadow model's walk-forward xP as an independent referee
  (`research/out/walk_forward.parquet` is only rebuilt by `research.run`, next at GW19).
- Verdict: REJECTED. Keep FT value 1.5 and the hit bar of 6. "Never hit" PARKED until the GW19
  referee run.
