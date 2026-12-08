# Who picks up the runner? Project plan

Status as of 2026-12-09. Deadline **18 December 2026**. Single author: Mahmoud Aoun.
Companion notes: `crosses_definitions.md` (pre-registered definitions, gates, tests), `decisions.md` (dated log of every decision and result), `research/originality_check_2026-12-08.md` (competitors and literature).

## 0. Problem definition (agreed 2026-12-09, starting point for 10 Dec)
**Title:** Who picks up the runner?

**Context.** In open play, when a cross comes in, attackers run into the box. In our 20 A-League matches, 624 cross situations led to 171 shots and 26 goals within 10 seconds.

**Question.** When a cross comes in, how should defenders deal with the runners, and how much danger does getting it wrong cost?

**Part 1: who is dangerous?** Which runners does the crosser pick out? So far: the ones arriving at speed towards goal, not the free ones.

**Part 2: can defending stop it?** Once a runner is picked out, does having a defender close to him (goal-side, within 2 m) lower his chance of winning the ball? So far: yes, it roughly halves it. Still to be confirmed.

**The fix.** For each cross: which defender should have picked up which runner, could he have got there in time, and how much xG would that have prevented?

**Success means:**
1. Parts 1 and 2 hold on the 10 matches we have not analysed yet (tests H1 and H2, run once).
2. The fix gives reachable suggestions that reduce modelled danger and stay stable when its assumptions change.
3. Everything reproduces from one command in a clean environment.

**Not in scope:** rest defence, corners, ranking teams.

**First steps on 10 Dec:** run the confirmation tests once; refit both parts on all 20 matches; write the fix's definitions for review before building it.

## 1. The case
**Problem.** Crosses are one of the main ways goals arrive: in our 20 A-League matches, 624 open-play cross situations led to 171 shots and 26 goals within 10 seconds (the matches had 66 goals in total). Defending them comes down to one coaching question: who picks up the runner, and does it matter?

**What we found so far.** The crosser does not pick the free runner; he picks the *arriving* one. Space only matters afterwards, in the contest for the ball, which is where the defender can act.

**What we deliver.** A two-stage, tested model of crosses (who gets picked out, who wins the ball) and a prescriptive layer that says, for every cross, which defender should have picked up which runner, whether he could have got there, and how much danger that would have removed (in xG).

**Why it is new.** No public 2026 or 2027 Analytics Cup entry works on crosses (search of public repos, 2026-12-08); the crossing literature we found is video-coded or about corners. Close neighbours (`read-and-position`, `Defensive Body Language`) move defenders against generic threat; we assign defenders to runners with a model validated for crosses.

**Why this data.** It is where broadcast tracking can be trusted: at the cross, the runner and his nearest defenders are observed 96-97% of the time, against 22% for the back line after high possession losses (the reason we left rest defence).

## 2. Evidence so far
| Step | Result | Status |
|---|---|---|
| Rest defence feasibility (gate 1) | Back four observed 22% at attacking-third losses | Rejected direction |
| Originality check | Last-line / pose / counterfactual ideas taken by competitors; crosses open | Direction chosen |
| Gates G1-G6 | Only our tracking-only cross detector failed (recall 0.40); runners, observation, xG (AUC 0.74, calibrated), pairing, separation all pass | Done |
| K1: free at the cross → picked out? | No: 37.9% vs 37.6%, flat across distance | **Failed, reported as a finding** |
| Discovery (10 matches) | Picked out depends on the run (under 2 m/s: 6%; over 6 m/s: 49%). Winning the ball depends on space (tracked 21% vs free 47%), and this survives adjusting for location | **Exploratory, to confirm** |

## 3. Hypotheses to confirm (10 held-out matches, run once)
- **H1, the run decides who is picked out.** Model trained on discovery (location + number of runners + speed + closing speed) beats location + number of runners on the confirmation matches; log-loss gain CI excludes 0.
- **H2, space decides who wins the ball.** *Revised 2026-12-09, before the confirmation matches were touched:* among picked-out runners in the confirmation matches, the location-adjusted logistic coefficient of separation for `received` (l2 = 1.0, 95% CI by bootstrapping matches) must be positive with a CI excluding 0. In plain words: for two runners in the same spot, the one with more space wins the ball more often. Reason: uses every picked-out runner instead of only the tracked and free groups (more power with about 120 runners) and rules out the location explanation directly. The original free-minus-tracked difference is still reported.
- **H3 (secondary), blind side.** Blind-side runners win the ball more often; reported with its CI, decides nothing. Pose check on the two pose matches as validation of the geometric proxy.

## 4. Key definitions (full list in `crosses_definitions.md`)
| Term | Definition |
|---|---|
| Cross situation | SkillCorner `player_possession` with at least one `cross_receiver` run; open play; ends in a pass |
| Delivery t_d | End frame of that possession |
| Runner | Player of a `cross_receiver` run in that situation |
| Picked out | SkillCorner `targeted` |
| Won the ball | SkillCorner `received` (sensitivity: runner first to the ball in tracking) |
| Goal-side | Defender closer than the runner to the centre of the goal |
| Separation | Distance to the nearest goal-side outfield defender at t_d (capped at 10 m) |
| Tracked / loose / free | ≤ 2 m / 2-3 m / > 3 m (3 m = SkillCorner's `received_in_space` rule) |
| Speed, closing speed | Runner speed over the last 0.3 s before t_d; reduction of distance to goal over the last 0.5 s |
| Blind side | Angle at the nearest goal-side defender between ball (crosser) and runner > 90° |
| xG | Own ridge-logistic model on the 526 shots: distance, angle, header, defenders in the shot triangle, GK off the shot line, set-piece flag; held out by match |
| High-xG chance | xG ≥ 0.15 |

## 5. Method pipeline
1. Data: SkillCorner tracking, dynamic events, phases (`src/data/loading.py`).
2. Crosses and runners: SkillCorner labels (`src/features/crosses.py`); the duel code only needs a list of cross frames plus tracking, so any provider's cross events can be plugged in.
3. Duel over time: separation, goal-side, tracked/loose/free per frame, handovers, loss moment and mechanism.
4. Stage 1 model: P(picked out | run, location, number of runners).
5. Stage 2 model: P(wins ball | separation, location), plus xG of the resulting chance.
6. Prescriptive layer (section 6).
7. Outputs: figures, per-cross cards, a single entry point that reproduces everything.

## 6. Prescriptive layer: who should have picked up whom (to be pre-registered before building)
- **Reach.** For each defender, the goal-side spots within 2 m of each runner he could reach before the ball arrives, from position and velocity 1 s before delivery (reaction 0.3 s, top speed 7 m/s; sensitivity 0.2-0.5 s and 6-8 m/s). Only observed defenders.
- **Danger of a runner** = P(picked out) × P(wins ball | separation) × expected xG of his chance.
- **Assignment.** Defender-to-runner assignment that minimises total danger (Hungarian algorithm, `scipy.optimize.linear_sum_assignment`), at most one defender per runner, unreachable pairs excluded.
- **Outputs.** Per cross: actual vs suggested pick-ups and danger before/after. Per match and team: xG preventable by better pick-ups, recurring failures.
- **Why the counterfactual is cleaner than usual.** K1 shows separation does not change who is picked out, so the crosser's choice can be held fixed while the contest changes.
- **Checks.** Suggested pick-ups are reachable by construction; danger reduction vs a "nearest defender" rule; sensitivity to reach parameters; a few cases reviewed by eye.
- **Limits stated up front.** Model-based, not causal; attackers do not react; zonal duties (e.g. near-post cover) are not modelled in v1.

## 7. Success metrics
**Scientific**
- H1 and H2 pass on the confirmation matches.
- Stage models beat location-only baselines held out by match; xG calibrated (done: 60.9 vs 61 goals).
- Prescriptive layer: suggested assignments reduce modelled danger and stay stable under the reach sensitivity range.

**Competition criteria**
| Criterion | What we show |
|---|---|
| Relevance | Share of shots, high-xG chances and goals that follow crosses; a coach-level message ("you can't stop the cross going to the arriving runner; you can halve his chance of winning it") |
| Methodology | Pre-registration, gates, a failed test reported honestly, discovery/confirmation split, held-out validation, observation checks |
| Originality | First Analytics Cup work on defending crosses; two-stage finding; assignment-based fix |
| Communication | One cross card (actual vs suggested pick-up) and one two-stage chart; 3-min video |
| Open source | Provider-agnostic duel functions (cross frames + tracking), tests, single entry point, clean-environment run |

**Deliverables**
- `python -m` single entry point reproduces all numbers from a clean environment; tests pass.
- README ≤ 1000 words, ≤ 2 figures/tables, written by Mahmoud in his own words, aligned with the video.
- Video ≤ 3 min: what, why, how, implications and open-source potential.

## 8. Milestones
| Date | Milestone |
|---|---|
| Tue 9 Dec | Plan agreed; H2 revision decided; confirmation run (H1-H3); prescriptive layer pre-registered |
| Wed 10 Dec | Both stages refitted on all 20 matches (held out by match); relevance funnel; duel mechanisms |
| Thu 11 - Fri 12 Dec | Prescriptive layer built, sanity-checked, sensitivity done; xG preventable per team |
| Sat 13 Dec | Optional: pose check of blind side (2 matches); tracking-only detector v2 if time allows |
| Sun 14 Dec | Single entry point; clean-environment test; repo tidy; README structure |
| Mon 15 Dec | Final two figures; Mahmoud drafts README |
| Tue 16 Dec | Video script and recording (Mahmoud) |
| Wed 17 Dec | Buffer, final review, make repo public (with Mahmoud's OK) |
| Thu 18 Dec | Submit |

## 9. Risks and fallbacks
| Risk | Likelihood | Mitigation / fallback |
|---|---|---|
| H2 fails on confirmation (about 120 picked-out runners; discovery effect likely inflated) | Medium | Revised H2 for power. If it still fails: no defensive lever claimed; entry becomes the two-stage descriptive study (arriving runners, K1 null, duel mechanisms) |
| H1 fails | Low (strong discovery effect) | Report stage 1 as exploratory |
| `received` mixes defending with cross accuracy | Medium | Tracking check (runner first to the ball); report as limitation |
| Separation at delivery vs at ball arrival | Medium | Measure both; the fix targets arrival |
| Assignment ignores zonal duties | High (by design) | State it; keep near-post / goal-area cover as a v2 constraint |
| Hidden competitor on crosses | Unknown | Our edge is the two-stage result and the assignment, not the topic alone |
| Time (9 days, one author) | High | Pose and detector v2 are optional; freeze scope after 12 Dec |

## 10. Out of scope for now
Team report function (later), corners and wide free kicks, tracking-only cross detector v2, pose beyond the blind-side check.
