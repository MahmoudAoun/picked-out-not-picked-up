# Decisions

Record each decision with date, options considered, choice and why.

## Status (2026-10-19)
Research question **not locked**. Leading direction: rest defence at possession loss, evaluated with counterfactual defender positioning, uncertainty-aware. Waiting on three gate tests (below) before committing.

## Long-term vision (Mahmoud)
An all-phase defensive evaluator: define states of play clearly, evaluate a defence per state, generate counterfactuals across events, body pose and positioning, and produce a report that suggests marginal gains for defensive solidity (GNN for positioning, single-player improvements from body pose).
- Kept as the **roadmap / architecture**. The competition entry demonstrates one complete vertical slice.
- Why not the whole thing now: the format allows a 3-min video (raised from 1 min, see log) and a README of at most 1000 words with 2 figures; body pose exists for only 2 matches (1925299, 1996435), ~3.3 GB each, joints on ~1/3 of player-frames (`reference_docs/bodypose_README.md`); outcome labels are too sparse for a GNN (see below).

## Candidate ideas
| Idea | Novelty | Feasibility on our data | Verdict |
|---|---|---|---|
| A. Rest-defence counterfactuals (per-defender marginal gain within reachable positions, dense outcome, observed vs extrapolated handled) | Medium. Fujii lab (Dash et al. 2025; Umemoto & Fujii) is close; differentiators are the dense outcome, the per-defender counterfactual, broadcast-tracking uncertainty and match-level validation | Unproven. Gate tests 1-3 | **Leading** |
| B. Uncertainty-aware defensive metrics (masking benchmark) | Good (no prior work found, not exhaustively checked) | High | Built into A as a supporting layer, or the fallback headline if A fails |
| C. Pressing cost vs benefit (Robberechts value of a press plus structure left behind) | Medium; overlaps SkillCorner pressing chains | Medium | Parked |
| D. Shah-style positional optimiser | Low (2026 winner) | High | Rejected as a headline |
| E. Man vs zone marking HMM, ghost defender | Medium | Low (no ground truth) | Parked |
| F. All-phase evaluator incl. pose and GNN | High | Low for this entry | Roadmap only |

## Verified facts behind these choices (checked directly, 2026-10-19)
- **Shah (2026 winner)**: single-frame simulated annealing, hand-built xT-weighted pitch control plus pressure, one match, no phases, no validation (agent report; see `research/shah_deep_dive.md`).
- **Forcher et al. 2023** (JSSM, doi:10.52082/jssm.2023.707): 153 Bundesliga matches, TRACAB 25 Hz. Rest defence = players within 10 m in front of the deepest defender at ball loss; 12 s window; success = regain, failure = shot. 2,500 situations, only 75 failures (3%). AdaBoost **AUC 0.60**. Top predictors are post-loss (counterattack duration, number of opposing actions); at-loss structure (height, superiority, compactness) ranks 4th and lower.
- **Dash et al. 2025** (arXiv 2511.06191; co-authors include Umemoto and Fujii): **SkillCorner tracking 25 Hz + StatsBomb events**, 73 LaLiga 2023-24 matches (Barcelona, Real Madrid), 2,413 sequences after losses caused by direct opponent interaction; 10 subsequent events; failure = box entry, shot or goal. XGBoost AUC 0.724 (Barcelona) / 0.698 (Real Madrid). **Split is per sample, not per match** (possible leakage), which our match-level validation can improve on.
- **Our data at possession loss** (`end_type == possession_loss`, 20 matches): 1,475 losses (~74/match). Tracking present at the loss frame in 99.8%. Detected players of the losing team: median 7 of 11; 535 losses with 8 or more detected, 130 with 10 or more. Next phase for the losing team: 458 chaotic, 230 medium block, 140 high block, 76 defending transition, 37 defending quick break. `possession_epv_against_end` is nearly constant (mean 0.016, std 0.0023), so not usable as a target. Expected shots conceded at Forcher's 3% rate: ~45 in total, too sparse for a binary outcome.
- Earlier count of 3,305 losses mixed definitions (`team_possession_loss_in_phase` + last possession). Use 1,475 `possession_loss` events until failed passes are checked.

## Next: gate tests (fix definitions here before looking at results)
1. Detection rate of the deepest defenders at the moment of loss. If the last line is mostly extrapolated, rest-defence analysis on this data is fragile and that becomes the story.
2. Dense outcome: e.g. ball progression toward goal, final-third or box entry within N s. Define, check its distribution across losses, freeze thresholds.
3. Baseline model with leave-match-out validation: does structure at the loss beat a context-only baseline (ball position, phase, score, minute)?
Also: read Dash et al. and Umemoto & Fujii in full ourselves (main originality risk).

## Log
- 2026-10-17: All 20 matches downloaded (2 GB). Research by 8 agents in `notes/research/`.
- 2026-10-19: Evaluated ideas (table above). A leads, pending gate tests. Pose and GNN deferred to roadmap.
- 2026-12-08: Organisers raised the video limit to 3 min (must cover what / why / how / implications and open-source potential). README unchanged (1000 words, 2 figures/tables) but must be in the author's own words and match the video. Deadline unchanged: 18 Dec 2026. Updated `CLAUDE.md` and `claude/brief.md`.

## Research review (2026-12-08)
Verdict: the literature base is broad, carefully labelled and more rigorous than the 2026 winner's, but it does not yet support a winning entry because no result exists and the originality case for A is weaker than the table above says.
- Strong: Shah deep dive (no validation, static attackers, ignores extrapolation, objective not reported before/after); verified Forcher and Dash; data facts at possession loss; honest UNVERIFIED labels.
- Gap 1, originality of A: per-defender counterfactual gain within reachable positions is already close to Umemoto & Fujii (DRSO), Everett et al. AAAI-25 (marginal contribution, optimised defence, r = 0.71 with goals conceded) and Shah (TTI reachability). Bischofberger et al. 2026 and DEFCON 2025 cover per-defender credit. Only Forcher and Dash are verified by us; none of these four is weighed in the table. What stays new: transition-specific, broadcast-tracking uncertainty, match-level validation.
- Gap 2, originality of B: Choi 2026 (arXiv 2607.11548) already measures pitch-control error from hidden players with a masking protocol. B's claim must narrow to defensive metrics under SkillCorner's own extrapolation, not "missing data" in general.
- Gap 3, feasibility: gate tests never run. Forcher got AUC 0.60 on 2,500 losses; we have 1,475. A counterfactual optimiser on a weak model is not defensible.
- Gap 4, criteria balance: research targets Methodology and Originality; Communication and Open-source potential (40%) have no plan. Shah won on a clear, usable tool later merged into DataBallPy.
- Requirement change: the 3-min video makes rigour showable (what/why/how/implications), which favours us. The README must be in Mahmoud's own words: Claude drafts analysis and structure, Mahmoud writes the prose.
- Loose ends: failed passes vs `possession_loss`, whose shot `lead_to_shot` refers to, event vs tracking orientation.

## Gate 1 pre-registration (2026-12-08, written before looking at results)
Reframed from a go/no-go gate to a measurement: we use estimated positions either way; this sets how central uncertainty handling is.
- Losses: `player_possession` rows with `end_type == possession_loss`, all 20 matches. t0 = `frame_end`.
- Losing team's back line: the 4 outfield players (GK excluded via `player_role.acronym`) of the losing team closest to their own goal at t0, own goal from the event's `attacking_side` (tracking is in fixed broadcast coordinates; events are normalised to attack left to right). Ranking uses all positions, estimated included (unavoidable; noted).
- Primary metric: share of back-line player instances with `is_detected` at t0, by third of the loss. Secondary: same at t0+1 s and t0+2 s; staleness = seconds since that player was last detected; losses with at least 3 of 4 detected (size of a clean subset); detection of the other 6 outfield players for comparison.
- Decision rule (middle + attacking third losses, where rest defence applies):
  - at least 70% detected: estimates are a footnote, idea A stands as planned with a sensitivity check;
  - 40-70%: uncertainty handling becomes a core part of the method and the story (blended idea);
  - below 40%: rest-defence structure on this data is mostly estimated; headline shifts to B, or A is restricted to the clean subset.
- Sanity checks: tracking position of the player in possession at t0 vs the event's `x_end, y_end` (after flipping when `right_to_left`); one plotted loss frame.

## Gate 1 results (2026-12-08)
Script: `notebooks/01_gate1_detection.py` (full output in `data/processed/gate1_output.txt`, not committed). Sanity: carrier's tracking position matches the event end location (median 0.06 m), so orientation handling is right; sanity frame plotted.
- Back line (4 deepest outfield) detected at the loss: **attacking third 21.8%, middle third 50.4%, defensive third 73.3%** (1,472 losses with tracking). Same at +1 s and +2 s.
- Middle + attacking third combined: about 36%. The deepest player is observed only 16% of the time, the 2nd 25%, the 3rd 42%, the 4th 61%.
- Attacking-third losses: 272 of 568 have **none** of the back four observed; only 43 have 3 or more (clean subset). Middle third: 216 of 569. Defensive third: 245 of 335.
- Undetected back-line players are off-screen (2,777), not occluded (50); 436 had no camera footprint. Median 4.6 s since last seen, 8.1 s until seen again.
- **Decision per the pre-registered rule (below 40%): rest-defence structure at high losses is mostly estimated on this data. Idea A as planned is not viable.** Options: B as headline, A on a small clean subset, or a different question (below).

## Alternatives checked (2026-12-08, quick counts only)
- ~~Settled defence is well observed: 86% low, 81% high, 61% medium block.~~ **Wrong** (corrected same day): that quick check guessed the defended goal from the team's mean x, which is backwards in a high block. Corrected with the possessing team's `attacking_side` (validated: deepest defender median 20 m from own goal in low block, 48 m in high block) and last-line size from SkillCorner's `defensive_structure` first digit (4 or 5): last line detected **low block 80% (all observed 56%), medium 44% (24%), high 10% (3%)**, on `player_possession` start frames. Only the low block (defending the box) is well observed.
- Five at the back is common: 24% of labelled medium-block moments, 45% of low-block moments (`defensive_structure` 541/532/523). A fixed back four is wrong; size the last line from the label.
- Outcomes in settled blocks are denser: about 300 last-line breaks and 1,318 second-last-line breaks (SkillCorner labels on `player_possession`); shot within 10 s after 18% of low-block possessions. Caveat: line-break labels are built from the same tracking geometry, so any predictor must be measured before the break.
- Pose matches (1925299, 1996435): 936 + 1,025 on-ball engagements; engaging defender detected at start 95-97%. Engagement outcomes are sparse: beaten by movement 0.7-1.4%, by possession 0.7-1.0%, force backward 5-7%, reduce danger 3-4%.

## Originality check (2026-12-08)
Details: `research/originality_check_2026-12-08.md`.
- "Holding the line" has **low originality**: last-line trust in low block (`backline`), line height (`highline`), reachable counterfactual fix with pose vision (`read-and-position`), prescriptive re-simulation with pose posture (`Defensive Body Language`), line synchrony (2026 GSI entry). Idea B is taken by `backline`.
- Gap with good data: **defending crosses** (936 `cross_receiver` runs, 96-97% of runner and nearest defenders observed, 28.5% lead to a shot, 49 goals, 90 runs with pose). Not seen in any entry; literature is notational or corner-specific. Pending Mahmoud's decision.

## Evaluation of the crosses idea (2026-12-08)
Corrected counts (per situation, not per run): 624 cross situations (1.5 tagged runners each; 509 end in a pass, 43 in a carrier shot, 66 in a loss), 171 lead to a shot within 10 s, 26 to a goal (of 64 goals in the 20 matches). *(Corrected 2026-12-10, see "Goal counts": the matches have 66 goals; 624 includes 28 set-play situations; 171 counts situations, not shots.)* Runner-level: received and led to a shot 61, to a goal 18. About 23 runs per defending team-match (3-57), so roughly 70 per team over the dataset. GitHub search for cross/crossing entries: none (names/descriptions only).
- Relevance: strong. About 40% of goals here follow a tagged cross situation within 10 s *(corrected 2026-12-10: 33% for delivered open-play crosses, 38% for all open-play cross situations)* (association, not "goals from crosses").
- Data: the best-observed defensive setting we have (runner and nearest two defenders 96-97% detected).
- Main methodological trap: whether a free runner produces danger depends on the crosser picking him (32% targeted). Treat the runner's separation at delivery as the defensive outcome (dense, every run) and validate it against targeting and shots; runner-level shots (61) and goals (18) are too sparse to be the main target.
- Originality: moderate-high on the framing; overlap with generic per-defender value (`read-and-position` covers crosses as passes) and marking errors (`Defensive Body Language`, `ahmadelbabaa`). The defensible novelty is the runner-defender duel over time: who loses the runner, when, and where.
- Team-level claims weak (about 70 runs per team): report league patterns and case studies, do not rank teams.
- Verdict: best option available; go, with kill criteria fixed before results.

## Direction: defending crosses (2026-12-08)
Chosen by Mahmoud after the originality check. Definitions, gates and kill criteria pre-registered in `crosses_definitions.md` (pending Mahmoud's review of thresholds).
- Two outcome levels: chance quality (shots, own xG model, goals) and runner opportunity (separation, targeted, received, `xthreat`); combined only if K1 passes.
- Include successful runs (runner goals, high-xG chances) vs stopped runs to show what works.
- Open source: build a tracking-only cross and runner detector and test agreement with SkillCorner labels (G1, G2), so the tool works on any provider's tracking.
- No team ranking; a team-pattern report function is deferred.
- Facts behind it: no xG in the data (only SkillCorner `xthreat`, `xshot`); `cross_receiver` comes from SkillCorner's proprietary run classifier (thresholds not public; "movement toward the penalty area aimed at a possible cross", third-party wording, unverified); tracking has the team in possession in 73% of in-play frames but the player in only 25%; ball detected 81%.

## Crosses gates G1-G6 (2026-12-09)
Script `notebooks/03_gates_crosses.py`; output `data/processed/gates_crosses_output.txt`; tables in `data/processed/crosses/`. Sanity plot `figures/gate_cross_example.png` (left-wing cross; the 3 SkillCorner runners all found by the tracking-only detector).

| Gate | Result | Verdict |
|---|---|---|
| G1 tracking-only crosses vs SkillCorner | recall 0.40, precision 0.35 (482 primary S situations, 554 T crosses, 193 matched) | **FAIL** → S is primary; T ships as experimental (pre-registered) |
| G2 tracking-only runners (matched situations) | recall 0.82, precision 0.65 | PASS |
| G3 runner + 3 nearest defenders observed in ≥80% of run frames | 73.7% of 746 runs (median run fully observed) | PASS |
| G4 xG, held out by match | full model (l2 = 10, interior optimum after extending the grid to 1000): log loss 0.3226 vs geometry 0.3274 vs constant 0.3616; AUC 0.740; 60.9 xG vs 61 goals, inside [46, 77] | PASS |
| G5 pairing ambiguity at delivery | 17.3% (10.4% when the nearest goal-side defender is within 3 m); 35 runs with no goal-side outfield defender | PASS |
| G6 our separation vs `separation_end` | median abs diff 0.005 m, p90 0.46 m | PASS |

G1 diagnosis (exploration after the gate, does not change the decision):
- Misses are the detector, not the data: ball detected at 97% of missed deliveries; carrier more than 1.5 m from the ball in 39% of misses; nearest player is not the SkillCorner carrier in 24%; 10% of misses have ball speed under 8 m/s in the next 0.5 s.
- G1 design flaw (mine): S contains only crosses with a tagged `cross_receiver` run, so it is not a full cross list and "precision against S" understates the detector. Of 361 unmatched T crosses, 183 coincide with a SkillCorner pass by the same team within 1 s.
- Plan for the open-source detector (v2, separate from the main analysis): wider control radius and carrier from the last touch, tuned on 10 matches and evaluated once on the other 10, with precision judged against all SkillCorner passes into the box rather than S.
- xG: 22% of shots have held-out xG ≥ 0.15 and contain 29 of 61 goals. Goal label = `game_interruption_after == goal_for` (61); `lead_to_goal` (64) also counts rebounds. *(2026-12-10: 64 matching the player-goal count is a coincidence, +3 rebounds −3 goals with no labelled shot; see "Goal counts".)*

## K1 result (2026-12-09): FAIL
Script `notebooks/04_k1.py`, output `data/processed/k1_output.txt`, plot `figures/k1_targeted_by_separation.png`. Implementation details were fixed in `crosses_definitions.md` before running.
- 746 runners in 398 open-play crosses *(corrected 2026-12-10: 481; the count merged crosses from different matches sharing an event id; analyses grouped by match and are unaffected)* (20 matches); 287 targeted (38.5%). Separation at delivery: median 3.7 m; 63% free (> 3 m), 19% tracked (≤ 2 m).
- (a) Adding separation makes held-out prediction of `targeted` slightly worse: log-loss gain −0.0013 [−0.0020, −0.0007]; AUC 0.537 → 0.530. The location-only baseline itself barely predicts (AUC 0.54).
- (b) Targeted rate free 0.379 vs tracked 0.376: +0.003 [−0.069, +0.074].
- Targeted rate is flat across separation bands (0.29 at 0-1 m with n=17; 0.37-0.41 elsewhere). All sensitivities fail too (well-observed runs, 4 m boundary, closest-opponent separation).
- Secondary within-cross choice: freest runner targeted in 50.9% of 159 crosses vs 45.1% chance (no test pre-declared; weak at most).
- **Per the pre-registered rule: drop separation-at-delivery as a predictor of being picked out, and drop the Level 1+2 combination.** Interpretation (hypothesis, not tested): crossers aim at zones and arrival points, not at whoever is free when the ball is struck; the defender's job may matter more during the ball's flight and at the contact.
- Counts for a possible follow-up (outcomes only, no relation to separation looked at): of the 287 targeted runners, 116 received the ball and 75 were in situations leading to a shot within 10 s.

## Exploration after K1: who gets picked out, and who wins the ball? (2026-12-09)
Question from Mahmoud: if free runners are not the ones picked out, who are they; is it the run rather than the space?
- **Split fixed before looking** (`np.random.default_rng(2026).permutation(sorted(match_ids()))`):
  - discovery (explore freely): 1874553, 1886347, 1899585, 1959846, 1996436, 2007448, 2007721, 2010085, 2011166, 2016236
  - confirmation (touched once, for hypotheses written down after discovery): 1925299, 1927964, 1953632, 1986691, 1996435, 2006229, 2006363, 2013725, 2015213, 2017461
- Two outcomes kept apart: `targeted` (crosser's choice) and `received` among targeted (the contest with the defender).
- Candidate run features: number of runners in the cross, role, speed and closing speed at delivery, lateral direction (towards near or far post), separation change over the last 1 s, blind side (runner more than 90° from the ball as seen by his nearest goal-side defender), plus K1's location features. SkillCorner `xthreat` as a reference only.
- **Discovery results (10 matches, exploratory)** (`notebooks/05_who_is_picked_out.py`, output `data/processed/discovery_output.txt`; 440 runners, 251 crosses *(corrected 2026-12-10: 280, same counting bug)*, 167 picked out):
  - Picked out depends on the run, not the space: speed at delivery < 2 m/s 6%, 2-4 26%, 4-6 44%, 6+ 49%; closing on goal away 7%, 0-2 m/s 14%, 2-4 35%, 4+ 46%. Fewer runners → higher individual chance (1 runner 46%, 3 runners 32%). Role and blind side barely change being picked.
  - Held out within discovery: AUC location 0.52 → + n_runners 0.58 → + role and run 0.69 (log-loss gain +0.051 [+0.007, +0.093]). SkillCorner `xthreat` alone 0.44.
  - Winning the ball once picked out depends on space, not speed: tracked (≤ 2 m) 21% vs free (> 3 m) 47%; by band 1-2 m 23%, 2-3 m 32%, 3-4 m 25%, 4-6 m 47%, 6+ m 64%; blind side 46% vs 33%; speed bands 38-42%.
  - Reading: the runner's momentum decides who the cross goes to; the defender's distance decides who wins it. Original premise half right.
- **H2 location check (discovery only, 2026-12-09):** free runners are slightly deeper (mean x 37.4 vs 40.1 m) but the location-adjusted separation coefficient for `received` is +0.64 per SD [0.37, 1.07]; held-out gain within discovery +0.033 [−0.005, +0.083] (167 picked-out runners). Effect looks real but under-powered. Proposed H2 revision (location-adjusted continuous test) recorded in `project_plan.md`, pending Mahmoud's OK, before the confirmation matches are touched.
- Project plan written: `project_plan.md`.
- **H2 revised (2026-12-09, confirmation matches untouched):** primary test is now the location-adjusted separation coefficient for `received` (definition in `crosses_definitions.md`); free-minus-tracked difference reported only. Problem definition agreed and written at the top of `project_plan.md`; work resumes 10 Dec with the confirmation run.

## Goal counts reconciled (2026-12-10)
Script `notebooks/06_goal_counts.py`, output `data/processed/goal_counts_output.txt`. Checked by hand against the event rows.
- **66 goals** in the 20 matches = sum of `match.json` scores = 64 player goals + 2 own goals. Use 66 as the total everywhere.
- 61 shots carry `game_interruption_after == goal_for` (this includes Sakai's shot in 1899585, credited officially as Hughes' own goal). Two more shots scored but are labelled differently: 2016236 Botić's shot carries `goal_against` (Vriends' own goal); in 1925299 the `goal_for` label sits on Risdon's pass and Williams' shot carries `game_interruption_before == goal_for`. **63 goals are located at a shot.**
- Not in the event data as shots (3): Caputo's second goal in 2006229 was a penalty (no penalty event; the next kick-off follows a 5-min gap and is labelled `penalty_against`); De Vries (1886347) and Pijnaker (1899585) could not be placed.
- `lead_to_goal` on shots = 64 only by coincidence (+3 rebound shots, −3 goals without a labelled shot). It is not a goal count.
- Goals within 10 s after a cross situation (distinct goals, crossing team, same period):

| Set | Situations | Distinct shots | Distinct goals | Share of 66 |
|---|---|---|---|---|
| All cross situations | 624 | 177 | 26 | 39% |
| Open play (not `set_play`) | 596 | 167 | 25 | 38% |
| **Delivered open-play crosses** (also ends in a pass; D1 primary) | **482** | **120** | **22** | **33%** |

- Old figures were mixed: "624 open-play" included 28 set-play situations; "171 shots" and "26 goals" counted situations (two situations can precede the same goal); "64 goals" was `lead_to_goal`. **Headline from now on: delivered open-play crosses, 482 → 120 shots, 22 of 66 goals**, because it is the analysis sample (D1 primary). `project_plan.md` updated.
- Known xG label issue (not fixed, G4 already passed): the xG training data marks the Botić and Williams shots as non-goals (2 of 526 shots). Fix when the final pipeline refits xG.

## Confirmation script written, not run (2026-12-10)
- `notebooks/07_confirmation.py` implements H1-H3 exactly as pre-registered (l2 = 1.0, 2,000 match resamples, seed 0). It re-derives the split from its seed and asserts it, refuses to run twice (guard on `data/processed/confirmation_output.txt`), and records the script hash in its output.
- Run features moved to `src/features/crosses.py::run_features` (with a test). Before any confirmation outcome is used, the script asserts that it reproduces notebook 05's discovery features exactly (checked: 440 of 440 runners, zero difference).
- H2 statistic checked against the number agreed on 9 Dec: on discovery the script's H2 model gives +0.641 per SD, CI [0.37, 1.07] with 1,000 resamples, the same as recorded.
- **Dry run on discovery only** (5 matches train, 5 test; confirmation untouched): the code runs end to end. H1 failed (gain +0.009 [−0.040, +0.093], AUC 0.54 → 0.64), H2 passed (+0.71 per SD [0.30, 1.30], 69 runners).
- **H1 power check (discovery only):** over all 252 ways of splitting discovery into 5 + 5 matches, the gain is positive in 98% of splits but the CI rule passes in only 58%; leave-one-match-out on all 10 discovery matches gives +0.048 [+0.016, +0.082] (pass). The real test has 10 training matches and about 300 test runners, so power should be higher than 58%. The discovery effect is likely inflated, though, because features were chosen there. A H1 failure would therefore be weak evidence against the effect. H1 is unchanged; pending Mahmoud's review of the script before the single run.

## Confirmation run (2026-12-10): H1 PASS, H2 FAIL
Run once, with Mahmoud's approval, script hash `fd20d457c03d6011`. Output `data/processed/confirmation_output.txt`; follow-up tables `notebooks/08_full_results.py` → `data/processed/full_results_output.txt`. Held-out sample: 306 runners in 201 crosses, 120 picked out.
- **H1 (the run decides who is picked out): PASS.** Model trained on discovery, scored on held-out: log-loss gain +0.0435 [+0.0206, +0.0698] (6.7% of the baseline's log loss); AUC 0.626 → 0.702. Well calibrated by thirds (predicted 17/37/58%, observed 25/37/56%). Picked-out rate by speed at the cross: held-out 11% (< 2 m/s), 28%, 45%, 55% (6+ m/s); discovery 6, 26, 44, 49%. Fewer runners → higher individual chance replicates (1 runner 49%, 3 runners 25%).
- **H2 (space decides who wins the ball): FAIL.** Separation coefficient +0.137 per SD [−0.076, +0.343] (discovery +0.641). Free minus tracked +0.144 [−0.011, +0.304] (reported only). By band (held-out): ≤ 2 m 33%, 2-3 m 31%, 3-4 m 33%, 4-6 m 50%, 6+ m 55%. The discovery "tracked 21%" did not replicate; only runners 4+ m clear do better, in both halves (post hoc reading, not a test).
- **H3 (blind side, secondary): no effect.** 42% vs 40%, +0.024 [−0.180, +0.263] (discovery +13 points).
- Pooled 20 matches (includes discovery, so inflated; not a confirmation): stage 1 gain +0.047 [+0.027, +0.067], AUC 0.60 → 0.70; stage 2 coefficient +0.43 per SD [+0.22, +0.68], free 47% vs tracked 26%.
- **Pre-registered consequence:** the defensive lever (closer marking at the cross lowers the picked-out runner's chance of winning the ball) is not supported, so the prescriptive layer as planned (danger = P(picked out) × P(wins | separation) × xG) loses its middle term. The rule text in `crosses_definitions.md` says "both stages exploratory" if H2 fails. H1 did pass its own pre-registered test, though. **Pending Mahmoud:** whether H1 is reported as confirmed (Claude's recommendation, with this note as the reason), and the new scope of the entry.

## From runner to goal: funnel and separation (2026-12-10, exploratory, all 20 matches)
Script `notebooks/09_funnel.py`, output `data/processed/funnel_output.txt`. After the confirmation run, so nothing here is a test; the 4 m split below was chosen after seeing the H2 bands.
- **What `received` means in practice** (first possession within 5 s after the cross). Picked out and received (116): next touch is the runner's 63%, nobody 14%, another attacker 13%, a defender 8%. Picked out, not received (171): nobody touches it within 5 s 42% (out of play, or a clearance that is not a possession), a defender 36%, another attacker 13%, the GK 6%. `received` never occurs without `targeted`. So "not received" mixes defending (defender or GK wins it) with crosses that go nowhere; that weakens it as a defensive outcome.
- **Funnel:** 746 runners → 287 picked out → 116 received → 51 runner shots within 3 s (42 by receivers, 3 by picked out but not received, 6 by others; 10 headers per SkillCorner's flag) → **14 runner goals from 10.9 xG**. Cross level: 481 crosses → 120 shots by the crossing team within 10 s → 22 goals from 19.3 xG; the other 8 goals come later in the move (second balls, other players).
- **Crosses create good chances:** mean xG per shot 0.16 after crosses vs 0.10 for all other shots. 13 of the 22 goals after crosses came from shots with xG ≥ 0.15 (49 of 120 shots), against 16 of 41 for other shots. Goals are in line with xG (22 vs 19.3; runner shots 14 vs 10.9), so there is no sign that runners reach good chances but finish them badly.
- **Separation at the cross vs each step** (≤ 2 m / 2-4 m / 4+ m): picked out 38% / 39% / 38%; won the ball if picked out 26% / 30% / 55%; runner shots 6 / 9 / 36; xG 1.5 / 2.2 / 7.2; goals 1 / 2 / 11; xG per runner 0.011 / 0.008 / 0.022. Tight (≤ 2 m) vs loose (2-4 m) marking makes no visible difference; runners with nobody within 4 m account for 11 of the 14 runner goals. Their shots have slightly lower xG (0.20 vs about 0.25), possibly because free runners arrive deeper. Lead only: post hoc threshold, 14 goals, not causal.

## Runners vs standing players, and defending after the reception (2026-12-10, exploratory, all 20 matches)
Script `notebooks/10_box_options_and_finishing.py`, output `data/processed/box_options_output.txt`. Questions from Mahmoud: is a defender right to follow the runner and leave a standing attacker in a better spot? Does a close defender stop a receiver from scoring?
- **Data:** SkillCorner `passing_option` events list every attacker the crosser could pass to, with `targeted`/`received`; with `cross_receiver` runs they contain the target of all 482 delivered open-play crosses. 940 attackers in or within 2 m of the box at the cross (632 tagged runners, 308 not).
- **Movement beats position for being picked out.** Picked-out rate by distance from the goal line × speed at the cross: 6-11 m: standing (< 2 m/s) 18%, running (4+ m/s) 55%; 11-16.5 m: 13% vs 45%; edge: 0% vs 42%. Logistic over all box players: speed +0.77 per SD [+0.56, +0.98] given location (extends H1 beyond tagged runners; exploratory).
- **Overall danger per player (picked × received × xG):** standing within 11 m of the goal line 0.008 xG per player (67 players, 0 goals); running from 11 m to the edge 0.019 (395 players, 7 goals). Supports following the runner over a standing player in a better spot. Caveat: standing attackers may be standing because they are already marked, and crossers could adapt if defenders left them.
- **After the reception, a close defender makes no visible difference.** 222 crosses received by an attacker within 3 s → 75 shots straight from the reception, 14.1 xG, 17 goals. In good spots (spot xG ≥ 0.15, 47 receptions): goal-side defender within 2 m vs not, shot rate 75% vs 77%, xG produced 0.21 vs 0.21, goals 5 of 16 vs 8 of 31. Logistic shot ~ spot value + separation at reception: +0.09 per SD [−0.32, +0.55]. Small sample; the xG model already counts defenders in the shooting lane.
- **Reading (hypothesis): a cross is defended before the ball arrives.** Who is aimed at depends on movement (confirmed for runners); who wins it depends on whether anyone is within about 4 m at the cross (exploratory); once the ball is received in a good spot, pressure changes little (exploratory).
- Caution: all held-out matches are now used; every new finding is exploratory, and several cuts have been tried on the same data.

## H1 reported as confirmed (2026-12-14, Mahmoud)
H1 passed its own pre-registered test on the held-out matches, so it is reported as confirmed; H2 is reported as not confirmed. The rule text "both stages exploratory if H2 fails" was written for the combined two-stage claim; this reading is recorded here as the reason. Direction under discussion: rebuild the entry around "a cross is defended before the ball arrives". Calendar fix: the deadline is Friday 18 Dec (the plan's weekdays were wrong).

## Direction and priority check (2026-12-14, Mahmoud)
- Entry reframed as **"Who should you pick up? Defending crosses before the ball arrives"**: three-step finding (movement → picked out, confirmed; nobody within about 4 m → wins the ball, exploratory; pressure after the reception barely matters, exploratory) plus a priority rule and a check that flags crosses where it was broken. `project_plan.md` rewritten; CLAUDE.md updated.
- Priority check pre-registered as PC1-PC12 in `crosses_definitions.md`, before linking it to any outcome. Main outcome: **xG per cross**; shots and goals reported alongside (22 goals after crosses are too few to compare groups; goals track xG, 22 vs 19.3).
- Pose: not now (files not downloaded, about 3.3 GB each; about 10 usable picked-out moments in the two pose matches; two competitor entries already use pose). Future work.
- Timeline: Mahmoud works days; evenings Mon, Tue, Thu; Wednesday off for README prose and the video script.

## Priority check run (2026-12-14, exploratory, all 20 matches)
Script `notebooks/11_priority_check.py` (functions in `src/features/priority.py`, tests in `tests/test_priority.py`), output `data/processed/priority_check_output.txt`, review table `data/processed/priority_broken_crosses.csv` (175 rows). Built as PC1-PC12 define it. The threat model and coverage were run first with `--no-outcomes`; no handling choice was needed (no candidate had a missing feature).
- **Sample:** 482 crosses; 443 have at least one candidate in or within 2 m of the box (39 have none; their target is further out). 1,172 candidates (632 tagged runners), 2.65 per cross. In 116 of the 443 the target is not a candidate (outside the box + 2 m), so "top threat = target" uses the other 327.
- **Threat model (PC3):** held-out AUC **0.738** [0.718, 0.759] (speed alone 0.698; tagged runners only 0.690, in line with H1's 0.70; untagged 0.688). Top threat is the actual target in **59.9%** of the 327 crosses vs 44.8% by chance (+0.15 [+0.10, +0.20]); fastest candidate 55.7%.
- **Rule broken (PC6):** R = 4 m **175 of 443 (39.5%)** [0.35, 0.44]; R = 3 m 56.9%; R = 5 m 27.3%. 26 top threats have no goal-side outfield defender at all.
- **Why (PC7, R = 4 m):** covering space 165, covering a lower threat 7, no defender near 3. The pre-registered categories barely separate cases. Descriptive, not pre-registered: in 95 of the 175 a defender is within 4 m of the top threat but **not goal-side**, so "covering space" is mostly "close but on the wrong side".
- **Outcomes (PC8-PC9, R = 4 m):** xG per cross kept **0.038** vs broken **0.054**, difference **+0.016 [−0.001, +0.034]**; share with a shot 23.1% vs 28.0%, +0.049 [−0.030, +0.127]; goals 13 vs 10 (0.049 vs 0.057 per cross). First shot taken by the top threat: 21% kept vs 35% broken. One goal (0.56 xG, match 1927964) follows two crosses 2.5 s apart, one kept and one broken, and is counted for both (PC8 is per cross): 23 goals in the table vs 22 distinct.
- **Sensitivity (PC10):** R = 3 m +0.006 [−0.008, +0.019]; R = 5 m **+0.033 [+0.011, +0.056]** (shot share +0.11 [+0.04, +0.18]); top threat = fastest +0.014 [−0.010, +0.037]; **well-observed only (409 crosses) +0.007 [−0.011, +0.023]**. The 34 poorly observed crosses include 13 broken ones with 2.1 xG (0.16 per cross); in them the 3 nearest defenders are almost never all detected (3%), so "broken" there may partly be extrapolation error.
- **Team view (PC11):** broken share 15% to 56% by defending team (8 to 57 crosses each, wide Wilson CIs); descriptive only, no ranking.
- **Reading:** the threat ranking holds out of sample (success criterion 1 met). The link from a broken rule to xG at the pre-registered R = 4 m is in the expected direction but its CI touches 0, it is clearer at 5 m and weaker at 3 m, and it nearly vanishes on well-observed crosses. Cross-level evidence for "cover the top threat within 4 m" is weak; report as an association with these sensitivities. Decision on how to frame this in the README is Mahmoud's.

## Figure 1 draft (2026-12-14)
`notebooks/12_figure_three_steps.py` → `figures/fig1_three_steps.png` (function `src/visualization/figures.py:three_steps`), as specified in the plan: (1) picked-out rate by speed band, discovery vs held-out (held-out 11% < 2 m/s → 55% at 6+ m/s); (2) won-the-ball (`received`) rate of picked-out runners by nearest goal-side defender, all 20 matches (26% / 30% / 55%), labelled exploratory. 95% Wilson intervals. Open for Mahmoud: step 3 (pressure after the reception) is not in the figure; panel 2 uses `received`, which mixes defending with poor crosses (risk in the plan); titles are drafts.

## Why the priority check is inconclusive (2026-12-14, exploratory follow-up, not pre-registered)
Questions from Mahmoud after the run. Computed from `priority_crosses.parquet` and `priority_candidates.parquet`; new cuts, labelled exploratory.
- **Noise:** xG per cross has SD 0.103; 75% of checked crosses have no shot and the top 10% of crosses hold 68% of the xG. The R = 4 m gap (+0.016) is 1.6 standard errors; detecting it with 80% power would need about 650 crosses per group (we have 175 and 268), about three times the data.
- **Dilution:** the top threat is the one picked out in 196 of 443 crosses. When he is: xG per cross kept 0.038 vs broken 0.071, +0.034 [+0.005, +0.062]; well-observed only +0.023 [−0.011, +0.056]. When he is not: 0.038 vs 0.039, +0.002 [−0.020, +0.027]. The crosser does not seem to pick the top threat because he is uncovered (picked out 46% when broken vs 43% when kept), so the split is not obviously selection-driven.
- **Do defenders cover the likely targets?** Covered within 4 m: standing (< 2 m/s) 57%, 2-4 m/s 60%, 4-6 m/s 51%, 6+ m/s 48%. By threat tercile: high 58%, mid 55%, low 51%. No systematic neglect of the top threats: the gaps are cross by cross.
- **Claude's recommendation (for Mahmoud to decide):** no new rule (any rule chosen now would be picked after seeing these results). Keep the question and the tool, and change the claim: the threat ranking is tested; the link from an uncovered top threat to danger is in the expected direction, shows when the ball goes to him, and is not confirmed with 20 matches.

## Where attackers arrive, and cross cards (2026-12-14, exploratory)
- **Arrival positions** (`notebooks/13_projection_check.py`, no outcomes used). Ball flight to the reception: median 1.2 s (p10 0.7, p90 2.2; 222 receptions). Error predicting each candidate's position 1.2 s after the cross (1,170 candidates, 97% detected at +1.2 s): static 4.1 m median (6.8 m for 6+ m/s runners); constant velocity 1.5 m (p90 2.8); fitted linear model held out by match 1.0 m (p90 2.0). The attacker with the highest danger (P(picked out) × geometry xG at the predicted spot) is the same as with his actual spot in 90% / 93% / 94% of crosses: the method barely matters for the ranking; the fitted model is the most accurate. Adding spot xG changes the top attacker vs P(picked out) alone in 30% of crosses. SkillCorner `xthreat` is present on all 1,446 passing options of these crosses (not checked how it is computed).
- **Cross cards** (`notebooks/14_cross_cards.py`, `src/visualization/cross_card.py`): three options for figure 2 in `figures/fig2_cross_card_option{1,2,3}.png`, chosen from broken, well-observed crosses with at least 3 candidates where the top threat was picked out and a shot followed (highest xG first): selected to illustrate, not as evidence. Mahmoud to choose.

## How far can a defender change course in the last second? (2026-12-14, exploratory, no outcomes)
Raised by Mahmoud: reach must use each defender's speed and direction. Measured on 2,564 defender-moments (outfield defenders within 30 m of goal 1 s before a priority-check cross, detected at −1.3, −1.0 and 0 s). Distance moved in the last 1.0 s: median 3.7 m (p95 6.7). **Deviation from the momentum-only path** (position at −1.0 s + velocity over the previous 0.3 s × 1.0 s): median 0.8 m, p90 1.9, **p95 2.2**, p99 3.1, nearly the same whatever the starting speed (0-2, 2-4, 4+ m/s). Momentum dominates: in the last second a defender can shift only about 2 m from where he was already heading. D12's reach (0.3 s reaction, then 7 m/s in any direction, about 4.9 m) is more than twice as generous and ignores direction, so the reach model will be "momentum path + at most the observed p95 deviation". Observed deviations are what defenders did, not a hard physical limit.

## Assignment optimiser pre-registered (2026-12-14, Mahmoud)
Mahmoud approved building Levels 1 and 2 as one optimiser; definitions AO1-AO8 written in `crosses_definitions.md` before running. Reach uses each defender's speed and direction (Mahmoud). xThreat is the cross-check for danger. Open for later (Mahmoud): pose, because "smallest change first" suggestions depend on where a defender is looking and facing.

## Assignment optimiser run (2026-12-14, exploratory, all 20 matches)
`notebooks/15_assignment.py` (functions `src/features/assignment.py`, `src/models/arrival.py`; tests `tests/test_assignment.py`), output `data/processed/assignment_output.txt`, review table `data/processed/assignment_suggestions.csv` (239 rows). Built as AO1-AO8 define it; the script asserts that actual coverage equals PC5 for every cross.
- **Calibration (AO3):** deviation from the momentum point p95 2.24 m, p99 3.09 m (1.0 s, 2,564 defender-moments); 1.5 s window p95 4.39 m.
- **Danger (AO2):** spot xG at the arrival point median 0.15; SkillCorner xThreat exists for 80% of candidates; the two danger measures correlate 0.77 and pick the same top attacker in 83% of crosses; top attacker by danger = PC4 top threat in 73%.
- **Main (1.0 s, p95):** median 6 movable defenders per cross, 3 reachable (defender, attacker) pairs. Share of danger left uncovered: **38% as played → 14% with the best single change → 10% with the best coordinated change**. A single change helps in 54% of crosses (84% of rule-broken, 34% of rule-kept); coordination adds more in 17%; **the single change gets 85% of the coordinated gain**. Typical single move: the defender ends 1.3 m from where he was (p90 2.3 m); course change median 0.9 m, larger than 55% of observed ones; 16% need no course change (keep going).
- **Sensitivity:** p99 reach 38% → 12% → 6%; 1.5 s window → 10% → 5%; xThreat danger 40% → 16% → 13%; well-observed 38% → 13% → 9%. Same picture.
- **What followed:** xG per cross when a single change would have helped 0.051 vs 0.036, +0.015 [−0.006, +0.038]; goals 11 vs 12. Inconclusive, as for the rule.
- **Caveat found after the run (not pre-registered):** 39% of the single-change gain comes from near misses (the attacker's nearest goal-side defender was 4-5 m away; median move 0.6 m) and 33% from attackers with no goal-side defender within 8 m, often a defender close but on the wrong side (median shift 0.7 m). Much of the gain is small moves across the 4 m and goal-side lines, whose importance is not established (tight vs loose marking looked the same; H2 failed; 4 m is post hoc). Read the 38% → 14% as "what the rule's definition says was fixable", not as danger prevented.
- **Cards:** option 2 (Bérenguer) turned out to be a near miss (5.2 m → 4.0 m) needing a course change larger than 95% of observed ones: weak example. Option 4 added (match 1874553, 8_641): top threat picked out with nobody goal-side within 11 m; the fix needs a smaller course change than 97% of observed ones (keep running); no shot followed. Card wording corrected: goal-side is "closer to goal than him", not "between him and goal".

## Independent moves, labels and instructions; figure 2 chosen (2026-12-15, exploratory)
AO9-AO10 written in `crosses_definitions.md` before computing (Mahmoud's questions after the AO run). Same script, output and table (now with `label`, `instruction`, `switch`, `U_indep`).
- **Each defender alone (AO9):** if every defender makes his own best move without coordination, uncovered danger is 12% of the total (as played 38%, best single change 14%, coordinated 10%). Two defenders chase the same attacker in 23% of crosses, but the result is worse than the best single change in only 3% and never worse than as played: individual good decisions get most of the way and coordination adds little. Sensitivity runs agree (worse than single in 2-10%).
- **What kind of fix (AO10 label, single changes, 239 crosses):** near miss 102 crosses / 39% of the gain (median course change 0.6 m); wrong side 86 / 51% (1.1 m); free runner 51 / 10% (1.5 m).
- **Instruction:** tighten 129 / 41% of the gain; get goal-side 57 / 36%; keep going 38 / 14%; pick him up 15 / 9%. Switching away from another attacker is rare (0-13%). The suggested fixes are the classic marking instructions (be goal-side, be tighter, stay with your run); whether they matter at these margins is not established.
- **Figure 2 (Mahmoud):** option 4, match 1874553 possession 8_641 → `figures/fig2_cross_card.png` (`notebooks/14_cross_cards.py`; options with `--options`). The attacker is labelled "wrong side": Burke-Gilroy is 3.1 m away but not goal-side, nobody goal-side within 11 m. The instruction is for Bility to get goal-side of Goodwin (an inside step of about 1.2 m, a smaller course change than 97% of observed ones).

## Wrong side vs goal-side, and the single entry point (2026-12-15)
- **Wrong side (exploratory, new cut, Mahmoud's question).** Picked-out runners (287) by the defender at the cross: goal-side within 4 m (160) won the ball 29%, shot 8%, xG per runner 0.018; **close but none goal-side (55)** 47%, 24%, 0.059; nobody within 4 m (72) 61%, 28%, 0.042. Wrong side minus goal-side, won the ball: +0.19 [+0.08, +0.30] (match bootstrap). With tight ≈ loose goal-side marking, the side seems to matter more than the distance. Caveats: post hoc, 55 runners, "close" uses the closest opponent (GK included).
- **What the optimiser optimises (for the README).** Danger left open = Σ over attackers with no goal-side defender within 4 m at the cross of (chance the cross is aimed at him × spot xG where he arrives): a goal-chance proxy, not goals prevented, because the size of the covering effect is not established.
- **Single entry point:** `run_all.py` (downloads the data if missing, runs 03-15 in order, logs to `data/processed/logs/`, then the tests). 07 is skipped when its output exists; in a clean checkout it runs and reproduces the 10 Dec run (same script and seed). Running the clean-environment test therefore runs 07 in a fresh copy: Mahmoud to OK. `notes/readme_numbers.md`: numbers to write the README and video from.
- **Reproduction check (15 Dec):** `run_all.py` ran all steps in 84 s with cached tracking (07 skipped), 22 tests pass. Compared with a snapshot taken before the run: the two review tables are byte-identical, all 18 intermediate tables are identical up to row order (some steps group without fixing the order), and every printed number matches (the only text differences are the order of three matches in one list and a blank line). A clean environment adds the 2 GB download and parsing the raw tracking.
- **07 in a fresh copy (Mahmoud, 15 Dec):** approved running `07_confirmation.py` once in a fresh copy of the repo (clean-environment test), because the unchanged script with the same seed cannot change the 10 Dec result; its output must match 10 Dec exactly. The 07 run in this repo stays the only confirmation; no setting was changed.
- **requirements.txt fixed (15 Dec):** a fresh install found the last line merged (`jupyter>=1.0.0pytest>=8.0.0`), so pytest was not installed, and unpinned versions pulled newer packages (polars 2.2 instead of 1.44). Now pinned to the exact versions that produced every result (Python 3.12).
- **Clean-environment test (15 Dec, passed):** fresh copy with only the files git would publish (72), new Python 3.12 venv from the pinned `requirements.txt`, then `python run_all.py`. It downloaded the SkillCorner data (84 files, byte-identical to ours: the open data has not changed) and ran all 13 steps including **07, whose result is identical line for line to 10 Dec** (same script hash fd20d457c03d6011), then 22 tests. Every table, every printed number and both README figures (pixel-identical) match this repo. Steps took 139 s after the download. Fixes made on the way: 06 printed a list in run-dependent order (now sorted); 15 wrote its table with run-dependent column order (now fixed; values were always identical); `--from` now follows the run order. Only difference left: `gate1_depth.parquet` from the dropped rest-defence script 01, not part of the entry.
- **Open, for Mahmoud:** `.gitignore` excludes `figures/`, so the README figures would not appear on GitHub; nothing from this week is committed yet.
