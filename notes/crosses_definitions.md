# Defending crosses: definitions and gate tests (pre-registration)

Written 2026-12-08, **before** any outcome analysis. Every number below is a parameter fixed now; any later change is logged in `decisions.md` with the reason. Gates check feasibility only and do not look at how defending relates to outcomes (G4 uses shots, but not crosses).

## Question
Who picks up the runner? In open-play crosses, how do runners get free from their defenders over the course of the run, how much danger does that create, and what would have kept them tracked?

Scope: open-play crosses only. Set pieces (`defending_set_play`) are excluded; corners are future work.

## Two levels of outcome (combined only if both hold)
- **Level 1, chance quality (situation):** shots and their xG within 10 s of a cross, plus goals.
- **Level 2, opportunity (runner):** was the runner free at delivery, was he targeted, did he receive, what was his threat. SkillCorner `xthreat` is the probability of a goal within 10 s if he received the ball.
- Combination (only if K1 passes): expected danger of a cross = Σ over runners P(targeted | separation, location) × P(shot | received) × mean xG of such shots.

## Definitions

**D1 Cross situation.** Two sources, compared in gate G1:
- *S (SkillCorner labels):* a `player_possession` with at least one associated `cross_receiver` off-ball run. Primary set: those ending in `end_type == pass` (509 of 624).
- *T (tracking only, provider-agnostic):* the ball is released by an attacking player who is either wide of the penalty area in the attacking third (`x_attack ≥ 17.5 m` and `|y| ≥ 20.16 m`) or near the byline inside the box edges (`x_attack ≥ 41.5 m` and `|y| ≥ 9.16 m`, i.e. outside the goal-area width), and within 3.0 s it enters the penalty area (`x_attack ≥ 36.0 m`, `|y| ≤ 20.16 m`) or passes within 2 m of an attacker inside it. Release = first frame the ball is more than 1.5 m from the carrier and moving faster than 8 m/s. Phases tagged `set_play` are excluded.

**D2 Delivery frame t_d.** S: the possession's `frame_end`. T: the release frame from D1.

**D3 Runner.** S: the `cross_receiver` run's player. T: an attacking outfield player other than the carrier who, at t_d, is inside or within 5 m of the penalty area, and whose displacement over [t_d − 3 s, t_d] is at least 6 m towards goal with peak speed at least 4 m/s.

**D4 Run window.** From the run start t_s (S: run `frame_start`; T: first frame of the 3 s window with speed ≥ 2 m/s) to t_d.

**D5 Defenders.** Outfield players of the defending team; GK excluded from marking but kept for xG features.

**D6 Duel over time.** At each frame in [t_s, t_d]:
- *nearest defender* = minimum distance to the runner; *goal-side* = defender closer to the goal centre than the runner;
- state: **tracked** if a goal-side defender is within 2.0 m; **loose** if the nearest goal-side defender is 2.0–3.0 m away; **free** otherwise. SkillCorner defines no tracked or marked state; the 3.0 m boundary matches its `received_in_space` rule (nearest opponent at least 3 m away), and goal-side matches its `goal_side_*` rule (closer to the centre of his own goal). Sensitivity: free boundary at 4.0 m;
- *initial marker* = nearest goal-side defender at t_s (if none within 3 m: "unmarked at start");
- *handover* = identity of the nearest goal-side defender changes and the new one stays nearest for at least 0.5 s;
- *loss moment* = last transition into free before t_d.

**D7 Separation at delivery (primary defensive outcome).** Distance from runner to the nearest goal-side defender at t_d. Secondary, SkillCorner-compatible: distance to the closest opponent (same definition as `separation_start/end`, which SkillCorner gives at the run's own start and end, not at delivery: run end is a median 0.6 s after delivery, p10 −1.8 s, p90 +1.0 s). Sensitivity: time-to-reach (reaction 0.3 s, 7 m/s).

**D8 Loss mechanism** (free or loose at t_d), first rule that applies:
1. *never picked up:* no goal-side defender within 4 m at any frame of the run;
2. *handover gap:* a handover occurred and separation rose by at least 1.5 m within 1 s of it;
3. *late run from deep:* at t_s the runner was more than 10 m outside the penalty area (`x_attack < 26.0 m`);
4. *outpaced:* same initial marker throughout, separation rose by at least 2 m;
5. *other.*

**D9 Outcomes.** `targeted`, `received` (SkillCorner, plus tracking check: runner is first attacker within 1.5 m of the ball after t_d); situation shot within 10 s (`lead_to_shot`); runner shot = runner takes a shot within 3 s of reception; goal (`lead_to_goal` on the shot); runner threat = `xthreat`.

**D10 xG model.** The data has no xG. Ridge-penalised logistic regression on all non-penalty shots in the 20 matches (set pieces included with a set-piece flag, because headers are rare in open play: 59 headers in 526 shots). Features from the tracking at the shot frame: distance to goal centre, goal-mouth angle, header flag, outfield defenders inside the shooter-to-posts triangle, GK distance from the shot line. Geometry-only (distance, angle, header) as the fallback. Fit and choose the penalty leave-one-match-out. Penalties are excluded (SkillCorner does not label them; flag shots taken from the spot at the start of a possession). **High-xG chance:** xG ≥ 0.15 (sensitivity 0.10 and 0.20). Two competitors fitted the same kind of model on this data (held-out AUC 0.72-0.74; geometry only 0.69), so the expected range is known before we fit ours.

**D11 Successful vs stopped runs** (what works and what doesn't). Successful: runner shot with xG ≥ 0.15 or goal. Stopped: runner tracked at t_d and not targeted. Contrast them matched on cross origin (left/right, deep/byline) and runner zone at t_d (near post / central / far post / edge of box). All runner goals (about 18) get case cards.

**D12 Fix (prescriptive).** For runs that end free: is there a defender who, from his position and velocity at t_d − 1.0 s, could reach a goal-side spot within 2.0 m of the runner's position at t_d (reaction 0.3 s, max speed 7 m/s)? Only detected defenders are used. Output: "fix available, by whom" vs "no reachable fix".

**D13 Pose (2 matches, exploratory).** At t_d, the defender nearest the runner: is the ball within ±60° of head yaw, the runner within ±60°, both, or neither ("ball-watching" = ball only). Joint errors from `p90_mae_cm` are propagated. Case studies only.

## Gate tests (run before any outcome analysis)
| Gate | Checks | Pass rule | If it fails |
|---|---|---|---|
| G1 | Tracking-only crosses (T) vs SkillCorner (S), matched within ±1.0 s | recall ≥ 0.80 and precision ≥ 0.70 | Use S as primary; ship T as experimental |
| G2 | Tracking-only runners vs `cross_receiver` runs in matched situations | recall ≥ 0.75 and precision ≥ 0.60 | Same as G1 |
| G3 | Observation in the run window: runner and his 3 nearest defenders detected in ≥ 80% of frames of [t_s, t_d] | ≥ 70% of runs | Restrict to well-observed runs and report the share |
| G4 | xG model held out by match | held-out log loss below both the constant model and geometry-only; total held-out xG inside the 95% Poisson interval of the goal count; AUC reported, not gated (with about 60 goals, AUC differences in the second decimal are noise) | Use geometry-only; if that fails too, drop Level 1 xG and use `xthreat` |
| G6 | Implementation check: our closest-opponent separation at each run's `frame_end` vs SkillCorner `separation_end` | median absolute difference ≤ 0.3 m | Find the bug before going on |
| G5 | Pairing ambiguity at t_d: second-nearest goal-side defender within 1.0 m of the nearest | ambiguous in ≤ 40% of runs | Report only "nearest goal-side defender", not who was responsible |

SkillCorner labels are model outputs, not ground truth: G1 and G2 measure agreement, not accuracy.

## Kill criteria (on results)
- **K1 (does separation matter?).** Among runners in delivered crosses, separation at delivery must (a) improve held-out log loss for `targeted` over a location-only baseline (runner x, y at t_d and cross origin), with match-bootstrap 95% CI of the improvement excluding 0, and (b) show a higher targeted rate for free than tracked runners, CI excluding 0. If K1 fails: drop the separation metric and the Level 1+2 combination; the entry becomes a descriptive "how runners get free" study.
- **K1 implementation details (fixed 2026-12-09, after the gates, before running K1):**
  - Sample: runners of primary situations (open play, possession ends in a pass); outcome = SkillCorner `targeted` (picked out by the cross, completed or not).
  - Separation = distance to the nearest goal-side outfield defender at t_d, capped at 10 m; no goal-side outfield defender → 10 m.
  - Location-only baseline features (attacking frame): runner x, runner y relative to the crosser's side (positive = crosser's side, i.e. near post), crosser x, crosser |y|. Full model = baseline + separation.
  - Both models: logistic, l2 = 1.0 (fixed, no tuning), leave-one-match-out. Improvement = mean per-runner held-out log loss (baseline − full). 95% CI by bootstrapping matches, 2,000 resamples, seed 0. Same bootstrap for (b): targeted rate of free (> 3 m) minus tracked (≤ 2 m).
  - Reported, not gating: well-observed runs only (G3 rule); free boundary 4 m; closest-opponent separation (SkillCorner-compatible).
  - Secondary, declared now: within-cross choice. In crosses with ≥ 2 runners and exactly one targeted, how often is the targeted runner the freest one, vs chance (mean of 1/n)?
- **K2 (is the duel measurable?).** If G5 fails, mechanism labels D8.2 (handover) are dropped.

## Confirmation after K1 (written 2026-12-09, after discovery, before touching the confirmation matches)
Discovery and confirmation matches are listed in `decisions.md`. Models are fitted on the 10 discovery matches only and scored once on the 10 confirmation matches; 95% CIs by bootstrapping confirmation matches (2,000 resamples, seed 0).
- **H1 (who is picked out: the run).** Features fixed from discovery: speed over the last 0.3 s before t_d and closing speed on goal over the last 0.5 s. Logistic (l2 = 1.0): location + number of runners + speed + closing speed vs location + number of runners. Pass if the confirmation log-loss gain has a CI excluding 0 (and positive).
- **H2 (who wins the ball: the space).** *Revised 2026-12-09, before touching the confirmation matches:* among picked-out runners in the confirmation matches, logistic model of `received` on the four K1 location features plus separation at delivery (l2 = 1.0); pass if the separation coefficient is positive with a match-bootstrap 95% CI excluding 0. The original free (> 3 m) minus tracked (≤ 2 m) rate difference is reported, not gating. Reason: more power (uses all picked-out runners) and rules out location as the explanation.
- **H3 (secondary, low power).** Among picked-out runners, `received` rate on the defender's blind side minus in view. Reported with its CI; not used to decide anything.
- If H1 and H2 pass, effect sizes in the README are re-estimated on all 20 matches and labelled as such. If H2 fails, the defensive lever is not supported and the entry reports both stages as exploratory.

## Priority check (PC): written 2026-12-14, before linking it to any outcome
Replaces the prescriptive layer of the plan (D12 and the xG-prevented assignment), which needed H2. Everything here is exploratory: all 20 matches have been seen. The coverage radius R comes from the exploratory separation bands (10 Dec), so outcome comparisons are associations, not the effect of better defending.

**Rule being checked.** At the moment of the cross, the attacker most likely to be picked out should have a goal-side defender within R.

- **PC1 Sample.** Delivered open-play crosses (D1 primary: open play, possession ends in a pass); t_d = delivery frame (D2). Expected: 482 crosses.
- **PC2 Candidates.** Outfield attackers other than the crosser, in or within 2 m of the penalty area at t_d (attacking frame, tracking positions). Outcome label `targeted` from `passing_option` events and `cross_receiver` runs (notebook 10: the target of every delivered cross is among them).
- **PC3 Threat score.** P(picked out) from a logistic model (l2 = 1.0) on all candidates: runner x, runner y relative to the crosser's side, crosser x, crosser |y|, number of candidates in the cross, speed over the last 0.3 s, closing speed over the last 0.5 s (definitions as in H1). Scores are leave-one-match-out, so a cross is never scored by a model that saw its match. This extends the confirmed H1 model (tagged runners) to everyone in the box; reported as an extension, with its held-out AUC and how often the top-ranked candidate is the actual target vs chance (mean 1/n).
- **PC4 Top threat.** The candidate with the highest threat score in the cross.
- **PC5 Covered.** At least one outfield defender (GK excluded) is goal-side of the attacker (D6) and within R = 4.0 m at t_d. Sensitivity: R = 3.0 and 5.0 m.
- **PC6 Rule broken.** The top threat is not covered.
- **PC7 Why (diagnosis, only when the rule is broken).** Take the outfield defender nearest the top threat at t_d. First rule that applies:
  1. *no defender near:* nobody within 10 m of the top threat;
  2. *covering a lower threat:* that defender is goal-side within R of another candidate with a lower threat score;
  3. *covering space:* otherwise.
- **PC8 Outcomes** (crossing team, within 10 s of t_d, same period; distinct shots): **primary: xG per cross**, the sum of held-out xG (G4 model) of those shots; reported alongside: share of crosses with a shot, goals (labels fixed in `06_goal_counts.py`). Also whether the first shot was taken by the top threat.
- **PC9 Comparisons.** Rule kept vs broken: mean xG per cross, difference with a 95% CI from 2,000 match-bootstrap resamples (seed 0); same for shot share; goals reported as counts. By diagnosis category: counts and mean xG, no CI (small groups).
- **PC10 Sensitivity (reported, none decides anything).** R = 3 and 5 m; top threat by speed alone instead of the model; well-observed crosses only (top threat and his 3 nearest defenders detected at t_d).
- **PC11 Team view (descriptive, no ranking).** Per defending team: crosses faced, share with the rule broken (with CI), xG conceded after broken vs kept crosses. Not used to rank teams (about 24 crosses per team).
- **PC12 Outputs.** A cross card (pitch at t_d: attackers coloured by threat score, defenders, a circle of radius R around the top threat, the diagnosis and what followed) and a table of all crosses where the rule was broken, with frame numbers for video review.
- **Known overlap:** notebook 09 already compared tagged runners' separation with goals (runner level). The cross-level comparison above has not been computed.

## Assignment optimiser (AO): written 2026-12-14, before running it
Prescriptive layer on top of the priority check (Levels 1 and 2 in `decisions.md`, 14 Dec). Exploratory: all 20 matches have been seen and nothing here has a held-out test. It says what was physically possible in the last second before the cross, not what would have happened.

- **AO1 Sample and players.** PC checked crosses (443). Attackers = PC2 candidates. Defenders = outfield defenders; the GK is never moved. *Fixed:* the defender nearest the crosser at t_d − 1.0 s, if within 5 m of him (he stays on the ball). *Movable:* the other outfield defenders within 30 m of the goal centre at t_d − 1.0 s, with tracking at t_d − 1.3 s and t_d − 1.0 s. Everyone else keeps his actual position.
- **AO2 Danger of each attacker.** d_a = threat_a × spot xG at his arrival point. threat_a = PC3 held-out score. Arrival point = position at t_d + displacement over 1.2 s (median ball flight) predicted by the linear model of notebook 13 (velocity over the last 0.5 s and the 0.5 s before, position, distance to goal, crosser position), fitted leave-one-match-out. Spot xG = geometry-only xG (distance, angle; D10), fitted leave-one-match-out on the shots; points behind the goal line are moved to 0.5 m in front of it. *Cross-check:* d_a^xT = threat_a × SkillCorner `xthreat` of that player in that possession (max over his `passing_option` / `cross_receiver` events); candidates SkillCorner did not list get 0, and their share is reported.
- **AO3 Reach.** Momentum point m_d = position at t_d − 1.0 s + velocity (over t_d − 1.3 s to t_d − 1.0 s) × 1.0 s. By t_d the defender can be anywhere within ρ of m_d. ρ = the 95th percentile of observed deviations from the momentum point, computed in the script on the calibration sample of 14 Dec (outfield defenders within 30 m of goal, detected at all three frames; 2.2 m when measured). No outcome is used.
- **AO4 Cover.** As PC5: an attacker is covered at t_d if a defender is goal-side (D6) and within R = 4 m of him. Defender d *can* cover attacker a if the distance from m_d to that region (the lens: within R of a and closer to the goal centre than a) is at most ρ. The required shift is that distance, and the suggested spot is the nearest point of the lens.
- **AO5 Plans.** Each movable defender either *stays* (his actual position at t_d and the attackers he actually covers) or *moves* to cover one attacker he can reach (then he covers only that one). Fixed and non-movable defenders stay. Covered set = union over defenders. Uncovered danger U = Σ d_a over uncovered attackers.
  - *Actual:* everyone stays (= PC5 coverage at t_d).
  - *Best single change (Level 1):* at most one defender moves.
  - *Best coordinated change (Level 2):* any number move.
  - Both are found by exact enumeration and minimise U; ties go to fewer moves, then the smaller total shift. By construction actual ≥ single ≥ coordinated.
- **AO6 Realism of a move.** Each suggested shift is reported with its percentile among the observed deviations (AO3), e.g. "a shift 60% of defenders exceed in a second" vs "one only 5% make".
- **AO7 Outputs.** Per cross: total danger D, U actual / single / coordinated, the suggested moves (defender, attacker, shift, percentile), and what followed (PC8, alongside, not as evidence). Summary: share of crosses where a single change lowers U; mean and total U for the three plans, as a share of D; the Level 1 vs Level 2 gap; the same with xThreat danger. U is in danger units (chance of being picked out × spot xG), not xG conceded: how much covering reduces danger is not known (H2 not confirmed), and the best plan does not depend on it as long as covering helps equally for every attacker.
- **AO8 Sensitivity (reported, decides nothing).** ρ = observed 99th percentile; decision window 1.5 s (momentum point and ρ recalibrated the same way over 1.5 s); xThreat danger; well-observed crosses only (PC10). Descriptive link to outcomes: mean xG per cross when a single change would have lowered U vs not, with a match-bootstrap 95% CI (2,000 resamples, seed 0).

**Added 2026-12-15, after the AO1-AO8 run (Mahmoud's questions), before computing them:**
- **AO9 Independent best moves (no coordination).** Each movable defender picks, on his own, his best single change: the option (stay, or move to cover one reachable attacker) that minimises U if everyone else stays as played; ties go to staying, then the smaller shift. All defenders then act at once. U_independent is evaluated on the combined plan, so two defenders can chase the same attacker and leave their own men. It is compared with actual, best single and best coordinated U (AO5).
- **AO10 Labels and instructions for a suggested move** (descriptive; the optimiser is unchanged). *Label* of the attacker to cover, from the actual positions at t_d: **near miss** = a goal-side defender within 5 m (but none within 4 m); **wrong side** = a defender within 4 m but none of them goal-side (and no goal-side defender within 5 m); **free runner** = otherwise. *Instruction* for the defender, first rule that applies: **keep going** (shift 0: his momentum path already reached the spot; he slowed or turned in the last second); **get goal-side** (he was within 4 m of that attacker but not goal-side); **tighten** (he was goal-side but more than 4 m away); **pick him up** (neither). Flag **switch** when the defender was covering another attacker at t_d.

## Free runners (FR): written 2026-12-15 after the exploratory checks, before running step 16
Why: Mahmoud decided that nothing using hindsight goes in the entry (`decisions.md`, 15 Dec). Each cross is judged from the picture a second before it, which is what a defender could see while he could still act. Written after the exploratory checks of 15 Dec (`check_lost_or_never.py`), so every result is **exploratory**.
- **FR1 Moment.** T = t_d − 1.0 s ("a second before the cross"). Sample: the 482 delivered open-play crosses (as PC1).
- **FR2 Runner (tracking only, at T).** Outfield attacker other than the crosser, in or within **7 m** of the penalty area at T (changed from 5 m on 15 Dec before any outcome was read: see the note below FR9), moving at ≥ 2 m/s over the 0.3 s before T (not "standing", as in figure 1) and not moving away from goal over the 0.5 s before T (distance to the goal centre not increasing). SkillCorner run tags are not used (they know the run happened).
- **FR3 Status at T.** *Marked:* a goal-side outfield defender (D6) within R = 4 m. *Wrong side:* an outfield defender within 4 m but none goal-side. *Free:* no outfield defender within 4 m. Wrong side and free together = *unmarked*.
- **FR4 At the cross.** The same test at t_d: an unmarked runner is *picked up by the cross* (goal-side outfield defender within 4 m at t_d) or *still free*.
- **FR5 Best-placed defender** (unmarked runners only). Movable defenders as AO1 but at T: outfield, within 30 m of the goal centre at T, tracked at T − 0.3 s and T; the crosser's marker (nearest to the crosser at T, if within 5 m) is excluded. Course change = distance from his momentum point (position at T + velocity over the previous 0.3 s × 1 s) to the goal-side 4 m zone (AO4 lens) around where the runner was heading (the same straight-line rule). Smallest course change wins; he can reach it if it is at most the p95 observed deviation from the momentum point (AO3, recomputed in the step, no outcomes used).
- **FR6 Instruction** (from the picture at T only): *get goal-side* (the best-placed defender is within 4 m of the runner but not goal-side); *pick him up* (otherwise). Flag *leave your man* when he was marking (FR3) another attacker who was standing still (< 2 m/s). *Nobody could reach him* when no movable defender is within the reach.
- **FR7 Outcomes.** Per runner: picked out (`targeted` from `passing_option` events and `cross_receiver` runs, as PC2; false if not listed); *won the ball* = the first player possession starting within 5 s after the cross is his (09's next-touch rule); his shot (a possession of his starting within 3 s after the cross that ends in a shot), its held-out xG, goal (06's goal fixes). Per cross: shot within 10 s, xG, goals (PC8).
- **FR8 Comparisons** (match bootstrap, 2,000 resamples, seed 0). Among picked-out runners: unmarked vs marked at T (won the ball, shot, xG per runner); among unmarked picked-out runners: picked up by the cross vs still free. Picked-out rate by status (as K1).
- **FR9 Sensitivity (reported, decides nothing).** R = 3 and 5 m; runner zone 5, 6 and 10 m; T = t_d − 0.7 s and − 1.5 s; runner ≥ 4 m/s; well-observed only (runner and his 3 nearest defenders detected at T); SkillCorner-tagged runners only (regression check: must reproduce the 15 Dec table, 745 runners).
- *Zone change (15 Dec, after the run without outcomes, before any outcome was read).* With 5 m, 24% of SkillCorner's tagged cross runners were outside the zone a second before the cross (late arrivals from deep). Mahmoud asked to try 5, 6, 7 and 10 m. Rule fixed before comparing: main zone = best agreement (F1) between our runners and SkillCorner's `cross_receiver` tags (a label of the run, not an outcome). F1: 5 m 0.603, 6 m 0.616, **7 m 0.620**, 10 m 0.608 (runners 851 / 923 / 1009 / 1255; tagged runners caught 65% / 69% / 73% / 82%). Main = 7 m; 5, 6 and 10 m are reported as sensitivity.

## Danger a second before (DS): written 2026-12-15 (late), before step 17 runs
Mahmoud asked to run the threat / danger / optimiser approach (PC3, AO2-AO5) with every decision taken from the picture a second before the cross. Known before writing (no outcomes): the threat model a second before is weak (held-out AUC 0.65, top threat = target 54% vs 45% by chance), and the stay-or-switch choice is rare (a switch needed for 27 of 372 reachable free runners). All results exploratory.
- **DS1 Moment and players.** T = t_d − 1.0 s; the 482 delivered open-play crosses. *Attackers:* every outfield attacker other than the crosser in or within 7 m of the box at T, running or standing (FR2's zone without the speed rule). *Checked crosses:* every attacker has all DS2 features (as PC1). *Defenders:* outfield defenders as FR5: movable (tracked at T − 0.3 s and T, within 30 m of goal, not the crosser's marker), the marker fixed; the GK never counts as cover.
- **DS2 Threat at T.** PC3's logistic model (l2 = 1) and features (runner_x, runner_y_rel, crosser_x, crosser_y_abs, n_cand, speed, closing_speed), computed at T with `delivery_positions` and `run_features` called with t_d = T; n_cand = attackers in the DS1 zone. Label: picked out (`targeted`). Held out by match. Reported: AUC; top threat = the picked-out attacker in crosses with exactly one.
- **DS3 Arrival point.** Where he will be when the ball arrives: position at T + displacement over 2.2 s (1.0 s to the cross + 1.2 s median flight), from AO2's linear model (`arrival_design`: velocity over the last 0.5 s and the 0.5 s before, position, distance to goal, crosser position, attacking frame with y positive on the crosser's side) refit with features at T and target = position at t_d + 1.2 s, held out by match. If a feature is missing: straight line (velocity over the last 0.3 s × 2.2 s); if that is missing too, his position at T. Error reported against actual positions.
- **DS4 Danger.** d_a = threat_a × spot xG at the arrival point; spot xG = geometry-only xG (distance, angle) fitted on the other matches' shots (`shots_xg.parquet`, as AO2); points behind the goal line moved to 0.5 m in front of it.
- **DS5 Cover and plans, ex ante.** Attacker a is covered at the cross if an outfield defender is in a's lens: goal-side and within R = 4 m of where a is heading (position at T + velocity over the last 0.3 s × 1 s, as FR5). *Carry on:* every defender at his momentum point (FR5; position at T if no velocity). *Move:* a movable defender goes to the nearest point of one attacker's lens if the course change is within reach (p95 of observed deviations, recomputed as FR5) and he does not already cover him; he then covers only that attacker. Plans as AO5 with `best_plans`: carry on, best single change, best coordinated change (coordinated skipped and counted if more than 500,000 plans). U = uncovered danger; reported as a share of total danger D.
- **DS6 His man.** For each defender at T: the nearest attacker (DS1 set) he is goal-side of within 8 m, positions at T (the recommended option; Mahmoud did not choose). For each suggested single move: does he leave his man; his man standing (< 2 m/s) or running; danger of his man vs the attacker he moves to. Also reported: top threat and top danger at T, and whether he is a runner.
- **DS7 Outcomes (only after the run without outcomes).** Per cross: shots by the crossing team within 10 s, their held-out xG, goals (PC8). *Primary:* xG per cross when the share of danger left open if everyone carries on (U_carry / D) is above the median vs at or below (match bootstrap, 2,000 resamples, seed 0). *Secondary:* the same with U_carry in danger units; xG per cross when the top-danger attacker is covered vs not if everyone carries on. *Descriptive:* whether the suggested move happened (that defender goal-side within 4 m of that attacker at the cross; positions only); stay-or-switch cases and what followed (counts only, too few to test).
- **DS8 Sensitivity (reported, decides nothing).** Straight-line arrival for everyone; reach = p99; R = 3 and 5 m; well-observed checked crosses only (every attacker and his 3 nearest defenders detected at T). *Not run (time):* T = 0.7 and 1.5 s, which would need the momentum point and reach recalibrated for each window; this differs from the plan approved on 15 Dec.

## Body pose: did the defender look at the runner? (PO): written 2026-12-16, before any pose data was downloaded or read
Mahmoud's question: can we show the defender could have made the decision and did not? Data: SkillCorner open body pose (29 joints, 25 fps, detected players only), which covers 2 of our 20 matches (1925299, 1996435): 48 crosses, 98 step 16 runners. A case study with counts, not a test; EXPLORATORY.
- **PO1 Sample.** Step 16 runners (main: 1 s before, 7 m zone, R = 4 m) in those two matches. Unmarked runners with step 16's best-placed defender (`def_id`); marked runners with their nearest goal-side defender within 4 m at T (baseline: do markers look at their man?).
- **PO2 Window.** Pose frames from T − 2 s to T (T = a second before the cross); pose frame = 2.5 × tracking frame (SkillCorner's pose README): 51 pose frames.
- **PO3 Head direction.** Ground-plane vector from the midpoint of the ears to the nose; gate: nose, lEar and rEar each `p90_mae_cm` ≤ 15 cm. Body direction (secondary): the left-to-right shoulder axis rotated by 90° towards the side the nose is on; gate: both shoulders ≤ 15 cm and shoulder width 0.25-0.60 m.
- **PO4 Looked at him.** Head direction within 30° of the direction from the defender to the runner in at least one gated frame of the window. Sensitivity: 20° and 45°; "in view at T": within 90° at the last gated frame up to T. Descriptive: share of gated frames with the head within 30° of the ball ("ball-watching").
- **PO5 Usable.** The defender has ≥ 10 gated head frames in the window; report how many pairs are usable and why the others are not (no pose, failed gate).
- **PO6 The decision.** Picked up by the cross = step 16's `marked_x`; within reach = step 16's `reachable`. No shots, xG or goals are read.
- **PO7 Report.** Counts only. Unmarked runners: looked (yes/no) × within reach (yes/no) × picked up by the cross (yes/no); the key cell is looked, within reach, not picked up. Markers: share who looked at their man (baseline). Ball-watching share by group. No tests (too few).
- **Card rule (fixed before drawing).** Among usable unmarked runners whose best-placed defender looked at him, was within reach and did not pick him up: the most frames looking at him (ties: faster runner). Gallery only; README use decided with Mahmoud.
- **Sanity before PO4-PO7 are computed:** joints sit at the tracking position (midHip within about 1 m); the ball in pose frame 2.5·f matches tracking frame f; one drawn frame with every defender's head direction.

## Relevance analysis (first result to show)
- Share of open-play shots, xG and goals within 10 s of a cross situation (S and T), vs other situations.
- Funnel: crosses → runners → free at delivery → targeted → received → shot → high-xG → goal.

## Later (not now)
- Team report function: a team's recurring loss mechanisms and fixes (no ranking).
- Corners and wide free kicks.
