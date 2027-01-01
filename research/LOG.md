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

## Sprint 3, 5 Dec 2026: does the minutes model over-punish an early-off start?

Script: `research/sprints/s03_minutes.py`. Prompted by the GW14 update brief, where the live model cut
Justin, Van Hecke and Tavernier to a 0.58 chance of 60 minutes after early withdrawals in GW13
(team news called all three tactical). Next-GW "60+ minutes" predicted for every player-GW in
2023/24 to 2025/26 with the live recency weights (0.6, 6 GWs), scoring a past start that ended
before 60 minutes as 0 (live), 0.5, 1, or a fitted weight (0.15, fitted on 2023/24).

| Period | Rule | Brier | Log loss | Case n | Case: actual 60+ | Case: predicted |
| --- | --- | --- | --- | --- | --- | --- |
| 2024-26 (test) | live | 0.1644 | 0.5837 | 235 | 0.443 | 0.574 |
| 2024-26 (test) | early start = 0.5 | 0.1662 | 0.5824 | 235 | 0.443 | 0.784 |
| 2024-26 (test) | early start = 1 | 0.1735 | 0.6206 | 235 | 0.443 | 0.994 |
| 2024-26 (test) | fitted 0.15 | 0.1644 | 0.5797 | 235 | 0.443 | 0.637 |

Case = last game a start of under 60 minutes after four 60+ games. By season the case rate was
0.31 / 0.48 / 0.40.

- Hypothesis REJECTED. After an early-off start, only 44% played 60+ the next week; the live
  model's 0.57 is if anything too high. Counting the start as partial evidence makes it worse.
- Caveat: the history has no injury flags, so players who went off injured are in the sample.
  The rate for unflagged players is higher, by an unknown amount.
- Brief impact: the GW14 update had overridden Justin to 0.9 on team news. At 0.6, the plan
  built on him fell 2.4 points behind; the correction swapped him for Elvedi (LEE, 60+ in each of
  his last five games), which wins under either estimate.
- Practice change: override a short-minutes cut only when the manager confirms the reason, and
  prefer a nailed alternative when the decision is close.

## Sprint 4, 8 Dec 2026: rotation after European and cup matches (backlog item 1)

Script: `research/sprints/s04_rotation.py` (data cached in `research/out/fci/`, output
`research/out/s04_rotation.parquet`). All-competition minutes from olbauday/FPL-Core-Insights
(2025/26 on; player IDs checked against FPL: 396 of 396 GW13 minutes match). Five new features as
known at each gameweek's first kickoff: all-competition and non-league minutes in the last 14 days,
matchday squads (all and non-league) in the last 14 days, and days since the last squad. Walk-forward
v1 overlay vs overlay plus the five features (same residual LightGBM).

| Period | vs live: rank IC (t) | vs v1: rank IC (t) | vs v1: top-20 pts (t) |
| --- | --- | --- | --- |
| 2025-26 GW6-24 (tuned) | +0.033 (5.1) | +0.002 (1.8) | -0.03 (-0.5) |
| 2025-26 GW25-38 (untouched) | +0.039 (6.9) | -0.001 (-0.6) | -0.04 (-0.3) |
| 2026-27 GW6-10 (untouched) | +0.047 (3.8) | -0.004 (-2.8) | -0.25 (-2.6) |

- Verdict: REJECTED. The gain over the live model is v1's own; the rotation features add nothing on
  top of it and are worse on the current season. v1 already sees league minutes over the last 1, 3
  and 6 gameweeks and starts in the last 6, which seem to carry most of the rotation signal.
- Caveat: only 2025/26 onward has the data, so the model learns these features from about one
  season. Worth one re-run at season end with a full second season (backlog item 5).

## Sprint 5, 16 Dec 2026: does v1 flatten the top end? (backlog item 1)

Script: `research/sprints/s05_top_end.py` (output `research/out/s05_top_end.parquet`). Two new
residual versions on v1's features: `overlay_tw` (sample weights (1 + xp)^2) and `overlay_q60`
(quantile objective 0.6). Scored per gameweek (h=0): realized points of each model's top-1 pick
(captain), top-3 mean, and top-20 bias (mean projection minus mean points within each model's own top 20).

| Period | Model | Captain pts | vs v1 (t) | Top-20 bias | Rank IC vs v1 (t) |
| --- | --- | --- | --- | --- | --- |
| 2025-26 GW25-38 (untouched) | live | 7.50 | -0.71 (-0.6) | +0.61 | -0.040 (-6.8) |
| 2025-26 GW25-38 (untouched) | v1 | 8.21 | | +0.19 | |
| 2025-26 GW25-38 (untouched) | tail-weighted | 7.36 | -0.86 (-0.8) | +0.35 | -0.012 (-4.9) |
| 2025-26 GW25-38 (untouched) | quantile 0.6 | 7.29 | -0.93 (-0.7) | +0.14 | -0.001 (-0.3) |
| 2026-27 GW6-10 (untouched) | live | 8.20 | -0.20 (-1.0) | +0.13 | -0.050 (-4.3) |
| 2026-27 GW6-10 (untouched) | v1 | 8.40 | | -0.90 | |
| 2026-27 GW6-10 (untouched) | tail-weighted | 8.40 | 0.00 | -0.50 | -0.016 (-6.0) |
| 2026-27 GW6-10 (untouched) | quantile 0.6 | 8.40 | 0.00 | -0.43 | -0.008 (-4.0) |

- Hypothesis REJECTED. v1 does not flatten the top: its own top 20 are closer to calibrated than the
  live model's (+0.19 against +0.61 on 2025/26 GW25-38), and its captain picks scored as well or
  better. Both fixes lose ranking accuracy and captain points against v1.
- Useful for the live brief: the live model overstates its own top 20 by about 0.6 points a week
  (selection on noise). Captain choices between close options should not lean on small xP gaps.
- Captain samples are small (19 GWs untouched); differences of under 1 point are not significant.

## Sprint 6, 23 Dec 2026: transfer flow vs FPL's own flags (backlog items 1 and 2)

Script: `research/sprints/s06_flow_flags.py` (output `research/out/s06_flow_flags.csv`). First test
with point-in-time flags: the collector's snapshots at each deadline and about 36 hours before, GW13-16.
Players the live model rated 75%+ to play 60 minutes at brief time; outcome = 0 minutes that gameweek.

| FPL flag at deadline | 5%+ of owners sold | Players | Played 0 minutes |
| --- | --- | --- | --- |
| none | no | 509 | 3.5% |
| none | yes | 52 | 1.9% |
| flagged | no | 11 | 27% |
| flagged | yes | 11 | 100% |

- Among unflagged players, selling did not predict blanks: AUC 0.41 at the deadline and 0.43 at
  brief time (19 blanks in 561). A logistic fit gives the flag z 7.4 and the ownership fall z 1.0.
- Item 1 (flow adds nothing once flags are known): SUPPORTED for unflagged players, which is exactly
  who the brief's flow alarm targets. This season's alarms (Palmer, Rogers, McGinn) were about form
  or off-field stories, and all three played.
- Where flow did separate outcomes is among flagged players: all 11 doubtful players with heavy
  selling missed out, against 3 of 11 without it. That is a better use of the same data.
- Item 2 (brief time vs deadline): no signal at either time, so nothing to compare yet.
- Verdict: PARKED with a direction. Four gameweeks is too few to change the brief (11 flagged
  players per group). Re-run at GW19 with seven gameweeks, then propose to Vuk: drop the alarm for
  unflagged players, and add one for flagged players who are being sold heavily.

## Sprint 7, 29 Dec 2026: FPL's starting price as a prior (backlog item 1)

Script: `research/sprints/s07_start_price.py` (output `research/out/s07_start_price.parquet`). New
column `value_start` (current price minus price change since the season's first panel row: FPL's
pre-season valuation, no crowd information). Two versions on v1's residual setup, walk-forward,
paired against v1 per gameweek (1 GW ahead):

| Period | Version | Rank IC vs v1 (t) | Won | Top-20 pts vs v1 (t) |
| --- | --- | --- | --- | --- |
| 2025-26 GW25-38 (untouched) | start price replaces current price | -0.0003 (-0.3) | 57% | -0.04 (-0.3) |
| 2025-26 GW25-38 (untouched) | start price added | -0.0008 (-0.7) | 43% | +0.01 (+0.1) |
| 2026-27 GW6-10 (untouched) | start price replaces current price | -0.0041 (-3.4) | 20% | -0.22 (-2.0) |
| 2026-27 GW6-10 (untouched) | start price added | -0.0025 (-1.9) | 20% | -0.19 (-0.9) |

- The residual IC of price seen earlier is already absorbed by v1's other features (minutes, xGI,
  season points); the starting price adds nothing out of sample and is worse this season.
- Verdict: REJECTED. No new shadow version.

## Sprint 8, 1 Jan 2027: flag-aware minutes after an early-off start (backlog item 4)

Script: `research/sprints/s08_early_off_flags.py` (output `research/out/s08_early_off_flags.csv`).
Early-off starts (started, under 60 minutes) in GW13-17, FPL flag at the next deadline from the
collector's snapshots, outcome 60+ minutes the next week, against the live model's logged p60:

| Group | Cases | Played 60+ next week (95% CI) | Live model p60 |
| --- | --- | --- | --- |
| All | 75 | 29% (20-40%) | 0.35 |
| Unflagged | 51 | 41% (29-55%) | 0.33 |
| Flagged | 24 | 4% (1-20%) | 0.39 |

- The hypothesis (unflagged early-off starters play 60+ about 80% of the time) is rejected: 41%.
- Side finding: the live model overrates flagged early-off starters (0.39 against 4%, n=24). Same
  direction as sprint 6: FPL's flag is the strong signal. A fix would touch the live minutes rule,
  which needs Vuk's agreement; re-test with GW18-22 first (n is small).
- Verdict: REJECTED (hypothesis); side finding PARKED and merged into the flow-alarm item.
