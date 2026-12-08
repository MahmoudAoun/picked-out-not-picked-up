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
Corrected counts (per situation, not per run): 624 cross situations (1.5 tagged runners each; 509 end in a pass, 43 in a carrier shot, 66 in a loss), 171 lead to a shot within 10 s, 26 to a goal (of 64 goals in the 20 matches). Runner-level: received and led to a shot 61, to a goal 18. About 23 runs per defending team-match (3-57), so roughly 70 per team over the dataset. GitHub search for cross/crossing entries: none (names/descriptions only).
- Relevance: strong. About 40% of goals here follow a tagged cross situation within 10 s (association, not "goals from crosses").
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
- xG: 22% of shots have held-out xG ≥ 0.15 and contain 29 of 61 goals. Goal label = `game_interruption_after == goal_for` (61); `lead_to_goal` (64) also counts rebounds.

## K1 result (2026-12-09): FAIL
Script `notebooks/04_k1.py`, output `data/processed/k1_output.txt`, plot `figures/k1_targeted_by_separation.png`. Implementation details were fixed in `crosses_definitions.md` before running.
- 746 runners in 398 open-play crosses (20 matches); 287 targeted (38.5%). Separation at delivery: median 3.7 m; 63% free (> 3 m), 19% tracked (≤ 2 m).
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
- **Discovery results (10 matches, exploratory)** (`notebooks/05_who_is_picked_out.py`, output `data/processed/discovery_output.txt`; 440 runners, 251 crosses, 167 picked out):
  - Picked out depends on the run, not the space: speed at delivery < 2 m/s 6%, 2-4 26%, 4-6 44%, 6+ 49%; closing on goal away 7%, 0-2 m/s 14%, 2-4 35%, 4+ 46%. Fewer runners → higher individual chance (1 runner 46%, 3 runners 32%). Role and blind side barely change being picked.
  - Held out within discovery: AUC location 0.52 → + n_runners 0.58 → + role and run 0.69 (log-loss gain +0.051 [+0.007, +0.093]). SkillCorner `xthreat` alone 0.44.
  - Winning the ball once picked out depends on space, not speed: tracked (≤ 2 m) 21% vs free (> 3 m) 47%; by band 1-2 m 23%, 2-3 m 32%, 3-4 m 25%, 4-6 m 47%, 6+ m 64%; blind side 46% vs 33%; speed bands 38-42%.
  - Reading: the runner's momentum decides who the cross goes to; the defender's distance decides who wins it. Original premise half right.
- **H2 location check (discovery only, 2026-12-09):** free runners are slightly deeper (mean x 37.4 vs 40.1 m) but the location-adjusted separation coefficient for `received` is +0.64 per SD [0.37, 1.07]; held-out gain within discovery +0.033 [−0.005, +0.083] (167 picked-out runners). Effect looks real but under-powered. Proposed H2 revision (location-adjusted continuous test) recorded in `project_plan.md`, pending Mahmoud's OK, before the confirmation matches are touched.
- Project plan written: `project_plan.md`.
- **H2 revised (2026-12-09, confirmation matches untouched):** primary test is now the location-adjusted separation coefficient for `received` (definition in `crosses_definitions.md`); free-minus-tracked difference reported only. Problem definition agreed and written at the top of `project_plan.md`; work resumes 10 Dec with the confirmation run.
