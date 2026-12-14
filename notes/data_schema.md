# Data schema

Written from direct inspection of the files (2026-10-17). Items marked **?** are unverified.

## Big picture
- `matches.json` lists **20 matches** (19 `closed`, 1 `not_started`: 1953632). Only match **1925299** is downloaded locally (Brisbane Roar 0-1 Perth Glory, 2024-12-21, Round 9).
- **All 20 matches are now downloaded** (`download_data.py --all`; `data/raw` = 2.0 GB, tracking ~90 MB/match). All 4 files exist for every match, including 1953632 (listed `not_started` but has full-length tracking, so its status label is not reliable; **? check its score/events before using**).
- Quality across all 20 matches: empty in-period frames 15.8–32.8% (mean 24.5%); detected share of player positions 49.1–65.8% (mean 56.8%). Match 1925299 is typical, not an outlier.
- Frame counts: 11 matches ~57–61k frames, but 5 matches (2011166, 2013725, 2015213, 2016236, 2017461) have ~70–72k. **? Reason not checked** (extra stoppage, extra time, or different period structure).
- Aggregates cover the full 2024/25 A-League (407 player-season rows, 13 teams) but contain no defensive tracking.

## Match 1925299

### `*_match.json`
Top-level: ids, score, date, stadium, `home_team`/`away_team` (+ kit colours), `home_team_playing_time` (minutes in/out of possession, "tip"/"otip"), `match_periods` (start/end frame per period), `players` (36 entries: role, position group, shirt number, start/end time, cards, goals, per-player playing time), `home_team_side` (list per period, e.g. `right_to_left`), `ball.trackable_object`, `pitch_length` 105, `pitch_width` 68.
- Home = Brisbane (id 1802), away = Perth (id 871).
- Period 1: frames 10–30240 (50.38 min).

### `*_tracking_extrapolated.jsonl` (97 MB, 61,301 lines)
One JSON object per frame (10 fps; 30230 frames = 50.38 min, consistent with 10 Hz):
`frame, timestamp, period, ball_data{x,y,z,is_detected}, possession{player_id,group}, image_corners_projection{...}, player_data[{x,y,player_id,is_detected}]`.
- Pitch-centred coordinates in metres (ball at kick-off ≈ (-0.66, 0.58)).
- **13,340 frames (21.8% of in-period frames, ~22 min) have no player data at all**, even though they are inside the two periods (P1 10–30240, P2 30250–61300). Only 19 empty frames are outside periods. Every non-empty frame has exactly 22 players.
- Empty stretches are long: biggest gaps are 1,378 and 1,367 frames (~2.3 min), then 674, 568, 471... So these are blocks of missing play, not isolated dropouts. Cause **?** (not confirmed; do not assume stoppages).
- Only `x, y` per player: no velocity, no team label. Team must be joined via `match.json` players list. Speed must be derived.
- `is_detected` flags observed vs extrapolated positions. Across non-empty frames only **57.9%** of player positions are detected (mean 12.7 of 22 per frame; P1 55%, P2 61%). Per-frame detected fraction: 5th pct 0%, median 64%, 95th pct 86%. The remaining ~42% are extrapolated.
- Ball: position present in 78% of frames (the non-empty ones); detected in 80.6% of those.
- `possession.player_id/group` gives who has the ball.

### `*_phases_of_play.csv` (483 rows)
One row per phase: `frame_start/end`, `period`, `team_in_possession_id`, `attacking_side`, phase types for both teams, start/end location (x, y, channel, third), and **team shape metrics**: `team_in_possession_width/length` and `team_out_of_possession_width/length` at phase start and end.
- Out-of-possession phase types: `medium_block` 160, `chaotic` 96, `low_block` 95, `high_block` 66, `defending_direct` 42, `defending_set_play` 13, `defending_quick_break` 9, `defending_transition` 2.
- Paired in-possession types: create, chaotic, finish, build_up, direct, set_play, quick_break, transition.

### `*_dynamic_events.csv` (5,222 rows × ~370 columns)
Event types: `passing_option` 2734, `player_possession` 1054, `on_ball_engagement` 936, `off_ball_run` 498.
- `on_ball_engagement` subtypes: pressure 281, recovery_press 224, other 193, pressing 176, counter_press 62.
- Columns on `on_ball_engagement` only: `pressing_chain`, `pressing_chain_length`, `pressing_chain_end_type`, `beaten_by_possession`, `beaten_by_movement`, `stop_possession_danger`, `reduce_possession_danger`, `force_backward`, `goal_side_start/end`, `simultaneous_defensive_engagement_same_target(_rank)`, `consecutive_on_ball_engagements`.
- On all event types: `last_defensive_line_x_start/end`, `delta_to_last_defensive_line_*`, `inside_defensive_shape_*`.
- On `passing_option`/`player_possession` (populated for ~3.6k rows): `organised_defense` (True 2149 / False 1457), `defensive_structure` (formation code, e.g. 4-4-2, 4-2-3-1), `n_defensive_lines`, line-break fields.
- Pressure on the ball carrier: `overall_pressure_start/end` (936 `player_possession` rows).
- Value models: `possession_epv_for/against_*`, `xthreat`, `xshot_*`, `xloss_*`.
- `fully_extrapolated` / `is_*_matched` flag tracking quality per event.

## Aggregates (A-League 2024/25, one row per player-team)
- `obr` (407×130): off-ball runs per 30 min in possession (`_p30tip`).
- `passing` (407×48): pass opportunities, completion, danger.
- `physical` (406×65): distance, running, sprints.
- All keyed by `player_id`/`team_id`, with `minutes_tip` (in possession) and `minutes_otip` (out of possession). None of the OBR column names match press/defen/engage, so these cover offence and fitness only.

## Quirks and gotchas
- Coordinates: pitch-centred metres, 105×68.
- Attacking direction: `home_team_side` lists a side per period. Direction flips at half-time; must be normalised before any shape or line-height metric.
- Frame rate 10 Hz (frame numbers include 10-frame offset before kick-off).
- Extrapolated vs observed: ~42% of positions are extrapolated. Any shape/line/marking metric built from all 22 players inherits that noise; consider a minimum detected share per frame, or weighting by `is_detected`. Event-level `fully_extrapolated`: ~17% of `passing_option` and ~2% of `player_possession` rows.
- ~22% of in-period time has no tracking at all. Tracking-based metrics cover only ~78% of play; events and phases cover the gaps.
- No team field in tracking rows. Join via player_id.
- One match means single-match conclusions need explicit caveats.

## Open questions
1. (Done) All 20 matches have tracking, events and phases. **Still open:** why 5 matches have ~12k more frames; whether `matches.json` status flag is wrong for 1953632.
2. (Done) Detected share 58% overall; see above. **Still open:** does it vary by pitch zone (e.g. far-side defenders, the team's own half)?
3. (Partly done) Empty frames are inside the periods, in long blocks. Cause unknown. **Still open:** do they coincide with `phases_of_play` rows and events (only 5 events start in empty frames, so events appear to cover them).
4. How are `defensive_structure` and `organised_defense` computed, and are they reliable enough to use as labels?

## Possession losses (checked 2026-10-19, all 20 matches)
- `player_possession` with `end_type == 'possession_loss'`: 1,475 (~74/match). Failed passes are probably recorded separately (end_type `pass` + unsuccessful outcome): **? not checked**.
- Tracking present at the loss frame (`frame_end`): 99.8%. The empty-frame gaps do not hit losses.
- Detected players of the losing team at the loss frame: median 7 of 11 (10th pct 3, 90th pct 9). 535 losses with 8 or more detected, 130 with 10 or more.
- Third of the loss: middle 572, attacking 568, defensive 335.
- `possession_epv_against_end` at loss: mean 0.016, std 0.0023, almost constant, so not usable as a target.
- `lead_to_shot` on loss events: 2%. **? Whose shot this refers to is not checked.**

## How estimated (`is_detected == False`) positions behave (checked 2026-12-08, all 20 matches)
Scripts: `notebooks/02_extrapolation_check.py` and ad hoc checks logged in `notes/decisions.md`.
- **Gaps are bridged offline, anchored at both ends.** Step into the first detected frame after a gap: median 0.2 m, p90 0.45 m, for every gap length (0.1 s to >60 s), identical to detected-to-detected steps. So estimates are joined to where the player reappears; error is likely largest mid-gap. Uncertainty proxy: time to the nearest detection, `min(s_since_detected, s_to_detected)`, not time since last seen.
- **Not straight-line interpolation.** For 10-20 s gaps the path deviates a median 3.5 m from the straight chord between the gap ends; players never sit static. Consistent with SkillCorner's "temporal and graph-based networks" (vendor wording).
- **Movement is smoothed.** 5-10 s runs: speed std median 0.48 m/s estimated vs 0.84 detected; median max speed 2.8 vs 3.8 m/s; p90 acceleration 1.4 vs 2.1 m/s2. Partly confounded (off-screen players are far from the ball and less active), but velocity-based features (pitch control, time-to-intercept, pressure) are least trustworthy for estimated players.
- **Vendor accuracy for off-screen players** (SkillCorner, 17 Nov 2026, 1,375 matches vs optical ground truth, V3 2024 → V4 2026): position MAE 3.40 → 2.55 m; within 4 m 75.1% → 82.8%; speed MAE 1.92 → 1.54 km/h; within 2 km/h 65.6% → 74.0%. Visible players: position MAE 1.03 → 0.71 m. Our open data is presumably V3 (phases spec says "generated from Tracking v3"; **?** not confirmed for the tracking files). Averages only; no breakdown by gap length.
- Undetected back-line players at possession losses are 98% off-screen, not occluded inside the camera view.

## Goals and goal labels (checked 2026-12-10, all 20 matches)
Script `notebooks/06_goal_counts.py`; details in `decisions.md` ("Goal counts reconciled").
- Ground truth: `match.json` `home_team_score + away_team_score` = 66 = player `goal` (64) + `own_goal` (2).
- Goal-ending shots: `player_possession` with `end_type == shot` and `game_interruption_after == goal_for` (61). Quirks: an own goal off the attacker's shot is labelled `goal_against` (1 case); a label can sit on the event before the scoring shot, which then has `game_interruption_before == goal_for` (1 case). `game_interruption_before == goal_for` on a shot is not reliable on its own (it also appears on a non-scoring set-play shot in 1886347).
- Penalties are not events: a scored penalty shows up only as the next kick-off, labelled `penalty_against`. `game_interruption_after` also takes `penalty_for/against`.
- `lead_to_goal` / `lead_to_shot` flag events in a sequence that ends in a goal/shot, so several events (and several shots, e.g. rebounds) share one goal. Never count goals with them.
