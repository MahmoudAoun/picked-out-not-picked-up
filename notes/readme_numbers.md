# README and video: numbers to write from

Rewritten 2026-12-15 (evening) after the rebuild: no hindsight, everything the tool says comes from the picture a second before the cross. Numbers come from the outputs in `data/processed/` (step logs in `data/processed/logs/`); every number reproduces with `python run_all.py`. Budget: README ≤ 1000 words, 2 figures in total; video ≤ 3 min. The README and video are Mahmoud's words; this file is the material.

Labels: **[C]** passed a pre-registered test on the 10 held-out matches · **[E]** exploratory (all 20 matches, after the confirmation run) · **[T]** pre-registered test that failed, reported as a finding · **[D]** count or description.

## Framing (agreed 16 Dec)
"Every coach says track the runner; the data shows how often it doesn't happen, when it is lost, and that being near him is not enough." Picking up a runner is a race to the space in front of him, won or lost before the ball is crossed. Step 17 stays out of the README. Outline: `video_outline.md`; README skeleton: `readme_skeleton.md`.

## Why this problem
- 20 A-League 2024/25 matches (SkillCorner tracking, events, phases of play). [D]
- 482 delivered open-play crosses were followed within 10 s by 120 shots and **22 of the 66 goals (a third)**. [D] `06`
- Shots after crosses are better chances: 0.16 xG per shot vs 0.10 for all other shots. [D] `09`
- Our own xG model (distance, angle, header, defenders in the shooting lane, keeper position): held-out AUC 0.74, 60.9 xG for **61 labelled goals** (2 more goals are not labelled as goals in the training data). [D] `03`

## Step 1. The cross finds the runners arriving at speed
- Being free at the cross does not get you picked out: 37.9% vs 37.6% for tightly marked runners. [T] K1 `04`
- Speed and closing speed predict who the cross finds, on matches held out until the end: log-loss gain +0.044 [+0.021, +0.070], AUC 0.63 → 0.70. [C] H1 `07`
- **Disclosure for "confirmed" (one sentence, from the independent review of 15 Dec):** H1 passed its pre-registered held-out test. The plan said to label both stages exploratory if H2 failed; we report H1 as passed because its test did not depend on H2 (decision logged 14 Dec). Or use the label "passed a pre-registered held-out test" instead of "confirmed".
- Wording (independent review, 15 Dec): "finds", not "picks": `targeted` is a SkillCorner model label, mostly "the attacker nearest to where the ball went".
- Figure 1, left: held-out picked-out rate 11% under 2 m/s → 55% at 6+ m/s (discovery 6% → 49%). [C] `12`
- At penalty-spot distance (6-11 m), a standing attacker is picked out 18% of the time and a running one 55%. [E] `10`

## Step 2. A second before the cross, you can see who will be free
All [E], from `16` (definitions FR1-FR9 in `crosses_definitions.md`, written before the step ran; zone changed from 5 to 7 m before any outcome was read).

**The picture a second before the cross (no outcomes used).**
- 1,009 runners (≥ 2 m/s, not moving away from goal, in or within 7 m of the box) in 419 of 482 crosses; median speed 4.4 m/s. [D]
- 46% had a goal-side defender within 4 m (marked), 41% nobody within 4 m (free), 13% a defender within 4 m but none goal-side (wrong side). 328 of 482 crosses had at least one unmarked runner. [D]
- By the cross: marked and kept 37%, marked but lost 9%, unmarked and picked up 14%, unmarked and still free 40% of runners. [D]
- Agreement with SkillCorner's cross-runner tags: 54% of our runners are tagged; 73% of tagged runners are our runners (the rest were further than 7 m from the box or slower than 2 m/s a second before). [D]

**What followed (286 picked-out runners).**
- Picked-out runners unmarked a second before won the ball (first touch after the cross) **40% vs 17%** when marked: +0.24 [+0.18, +0.29]. Shot 19% vs 8%: +0.11 [+0.04, +0.17]. xG per runner 0.04 vs 0.02. (Match bootstrap, 2,000 resamples.)
- **Getting to him late works:** unmarked a second before but picked up by the cross: won the ball 24% (n = 42), close to marked all along (17%, n = 132). Still free: 46% (n = 112): +0.23 [+0.04, +0.38]. Shot 25% vs 5%: +0.20 [+0.13, +0.28]; xG 0.05 vs 0.01 per runner. Figure 1, right.
- Being unmarked does not get you picked out more often (28% vs 29%, −0.00 [−0.07, +0.07]), the same as K1: the cross goes to the runner; the defence decides whether he is free when it arrives.
- Runners unmarked a second before and still free at the cross are 39% of picked-out runners and scored 5 of their 9 goals.
- Sensitivity (decides nothing): unmarked vs marked is positive in every variant, from +0.09 [+0.00, +0.18] (1.5 s before) to +0.25 (10 m zone, ≥ 4 m/s). Still free vs picked up is positive in every variant; the interval includes 0 for the 5 m zone (+0.22 [−0.02, +0.42]) and well-observed runners only (+0.19 [−0.02, +0.36]).

**Not a counter-attack effect (post-hoc check, 16 Dec, `18`).** [E]
- As the ball goes wide, nearly the whole defence runs back towards goal: in the median cross 8 of 10 outfield defenders are running towards their own goal at ≥ 2 m/s a second before. This is what defending a cross looks like, not only counter-attacks. [D]
- SkillCorner labels 394 of 482 crosses as a settled block (382 low block) and 88 (18%) as a transition, quick break, direct attack or chaotic play. 431 of the 547 unmarked runners are in settled crosses. [D]
- Against a settled block: unmarked vs marked, won the ball 42% vs 18%, +0.24 [+0.18, +0.29]; still free vs picked up by the cross 48% vs 26%, +0.23 [+0.02, +0.40]. In broken play the gap is the same size (+0.23 [+0.02, +0.42], n = 30 vs 28). All 5 goals by picked-out unmarked runners came against a settled block.
- Being near is not enough: picked-out runners with a defender within 4 m but on the wrong side won the ball 36%, vs 42% with nobody near and 17% when marked. [E] `16`
- Tighter than 4 m is no better: at the cross, picked-out runners within 2 m of a defender received the ball 26%, at 2-4 m 30%, free 55%. [E] `09`

**Could a defender get there? (the picture a second before only).**
- Reach: in the last second before these crosses, defenders end within 2.2 m of where their momentum was taking them in 95% of 2,666 cases (median 0.8 m). [D]
- For each unmarked runner, the best-placed defender is the one who needs the smallest change of course to get goal-side within 4 m of where the runner is heading. Within reach for **68%** (372 of 547): median change 0.5 m, and 32% were already on course. "Get goal-side" (he is close but on the wrong side) 12%, "pick him up" 56%.
- **32% of unmarked runners were out of every defender's reach a second before the cross**: the case for picking him up earlier, when the ball goes wide.
- Leaving a man who is standing still was needed in only 2% of cases.
- **Post hoc (chosen after seeing the goal cards, no interval):** picked-out runners who were out of every defender's reach a second before won the ball 66% (29 of 44) vs 30% (33 of 110) when a defender could reach them; they scored 4 of the 6 goals by runners unmarked a second before. The most dangerous runners are already out of reach a second before: the case for instruction 3. If used, label it post hoc.
- When an unmarked runner was picked up by the cross, the defender the tool names did it in 93% of cases: the rule names the defender a coach would expect.

## The instructions (Mahmoud kept 1, 3 and 4)
1. **Every runner needs someone goal-side before the cross. The nearest defender takes him, even if that means leaving a standing man.** Unmarked runners who are picked out win the ball 40% vs 17%; the best-placed defender rarely has to leave his man (2%).
3. **Pick him up early, when the ball goes wide.** A second before the cross, a third of unmarked runners are already out of reach; picked up in time, they do about as well as marked runners (24% vs 17%).
4. **The runner is the danger, not the man standing still.** H1 [C]; at penalty-spot distance a standing attacker is picked out 18% of the time, a running one 55% [E].

## The tool: a runner review for the defending team
- `data/processed/free_runners_review.csv`: one row per runner unmarked a second before the cross (547 rows): match, clock, frames a second before and at the cross, teams, runner, speed, status, the best-placed defender, the instruction, the course change and how it compares with real ones, whether he was picked up by the cross, picked out, first touch, shot, xG, goal, well-observed. [D]
- Figure 2 now carries one line on the defence: against a low block (SkillCorner's label), all 10 outfield defenders running back as the ball goes wide (16 Dec).
- **Figure 2 (runner card, chosen by Mahmoud from three options picked by a rule fixed before drawing; illustrates, not evidence).** Auckland FC vs Macarthur FC, 54:53. A second before the cross, N. Moreno runs in at 5.9 m/s; the nearest defender goal-side of him is 5.2 m away. Instruction for K. Adamson: pick him up. That needs a 1.9 m change of course in a second; defenders made a bigger change in 10% of the last seconds before these crosses. At the cross Moreno was still free (5.6 m); the cross found him, his first touch won it, and he shot (xG 0.32), no goal.

## Danger a second before (step 17, EXPLORATORY; not in the README, agreed 16 Dec; kept in the repo)
Same threat × danger × best-move approach as the dropped optimiser, but every input is the picture a second before the cross (positions, speeds and a forecast of where each attacker will be when the ball arrives). [E]
- **Top threat:** read a second before, the model's top threat is the attacker the cross goes to in 48% of crosses (chance 40%; AUC 0.64). A weak read; the top threat is a runner 91% of the time.
- **Where he will arrive:** forecast within 2.4 m (median) 2.2 s ahead; standing still would be 7.4 m off.
- **Danger left open (on the forecast, what a defender could see):** if every defender carries on, 43%; with the best single change, 17%; with coordinated changes, 11%. Level depends on the 4 m line (3 m: 58%, 5 m: 29%).
- **Does it matter? (pre-registered DS7, passed):** crosses with more of their danger left open (above the median share) were followed by 0.055 xG within 10 s vs 0.033: +0.022 [+0.007, +0.038]. Holds with a straight-line forecast and a wider reach and at 5 m; gone at 3 m (+0.006 [−0.012, +0.023]); borderline on well-observed crosses only (+0.017 [−0.000, +0.034]). Post-hoc: the effect is the same size within crosses with low and with high total danger, so it is not only "more attackers, more danger".
- **His man:** the suggested move is to the defender's own man in 58% of cases (get tighter), a real switch to another attacker in 35 of 292 (12%), and getting goal-side of the man he is already next to in 9.
- **Stay or switch?** The data cannot answer it: the defender made the suggested switch in 1 of 35 cases. When the switch was suggested and he stayed, 0.080 xG followed per cross (34 crosses, 1 goal), vs 0.044 when a tighten-up was suggested and not made: counts only, not a test.
- **Cards (gallery, illustrate, not evidence):** `figures/gallery/danger_fig2.png` (Moreno: top threat 36%, Adamson's own man; danger left open 44% → 0% with one change), `danger_switch.png` (Adamson leaving M. Mata for Moreno), `danger_tighten.png` (Ferreyra on Jakoliš), `danger_leave_man.png` (Brillante next to Nagasawa on the wrong side).
- **Review table:** `data/processed/danger_before_review.csv`, one row per cross (448): danger, share left open, after one change, top threat, top danger, the move, his man, whether it happened, what followed.

## Body pose: could the defender see him? (step 19, EXPLORATORY case study; in the README (section 5) and the video as "a first look", decided 17 Dec)
SkillCorner's open body pose (head and shoulders, 25 fps) covers 2 of the 20 matches: 52 runners unmarked a second before the cross, 41 within reach. Counts only. [E]
- Defenders watch the ball: the best-placed defender's head points within 30° of the ball for a median 76% of the 2 s before (markers 86%).
- 35 of 52 unmarked runners (not "free": 7 of the 10 below were wrong side) were never in the middle of his view in those 2 s; 27 of 52 were behind his head a second before the cross.
- 10 of 52 were in the middle of his view, within his reach, and still not picked up by the cross (of 41 within reach, 14 were in view; 4 of those were picked up). In 5 of the 10 he turned his head to the runner, away from the ball.
- Card: `figures/gallery/pose_looked.png` (Kikianis chasing Segecic, who is in the middle of his view in 50 of 51 frames of the 2 s).
- Limits: 2 matches (8 of the 10 in one), "in view" = head within 30°, not eye gaze; peripheral vision not modelled.

## Credit and originality (one sentence each)
- Neighbours: Shah 2026 (Analytics Cup winner) and `Arnoldek11/read-and-position` for reachable defender positions; the SSAC27 package `Jalzn/when-is-a-cross-decided` for tracking research on crosses (package README opened, paper not opened: cite the package).
- "We found no other public Analytics Cup entry on crosses (GitHub search, 15 Dec)." Not "first work on crosses".

## Dropped from the README
- The hindsight optimiser (38% → 14% danger left uncovered): it used where attackers were going to be. Mahmoud's decision, 15 Dec.
- "After the reception, pressure barely matters": the interval is about ±25 points. If mentioned: "we could not detect an effect of pressure after the reception".
- The priority rule and its xG test (`11`): inconclusive, kept in the repo for the record, not a README claim.

## Limits to state
- 20 matches, 482 crosses, 286 picked-out runners, 9 goals by them: associations, no team rankings.
- Not causal: a runner left free may be one the defence chose to leave; the data cannot show that picking him up would have stopped the chance. Getting to him late looks as good as marking him all along, but this is observed, not tested.
- The 4 m line was chosen after seeing the data (sensitivity at 3 and 5 m points the same way); the 7 m zone was chosen before outcomes by agreement with SkillCorner's tags.
- The runner's path is a straight line from his last 0.3 s; reach is what defenders did (95%), not what they could do at full effort.
- SkillCorner labels are model outputs; about 43% of player positions are extrapolated (well-observed checks reported above).
- Not in scope: corners and set pieces; body pose beyond a first look at the 2 matches that have it.

## Reproduce
Python 3.12: `python -m venv .venv`, `.venv/bin/pip install -r requirements.txt` (versions pinned), then `.venv/bin/python run_all.py` from the repo root. It downloads about 2 GB, then runs 15 steps and 35 tests; step 19 also downloads about 1.2 GB of body pose for 2 matches, once. Clean-copy check passed on 16 Dec, before pose was merged: fresh clone and environment, about 5 minutes after installing, every log identical. Re-time with pose in Friday's fresh-clone test.
