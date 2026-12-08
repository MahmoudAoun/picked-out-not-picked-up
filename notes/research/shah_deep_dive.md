# Amar Shah (2026 winner) deep dive vs our rest-defence project

Compiled 2026-10-18. Opened and read: his repo (cloned shallow to scratchpad/shah_repo; README, LICENSE, requirements, src/annealer.py, src/simulated_annealing.py, src/app.py, every cell of submission.ipynb with saved outputs), his blog post (WebFetch summary, not raw text), DataBallPy repo (cloned to scratchpad/dbp; databallpy/optimization/*.py read in full), DataBallPy docs page and CHANGELOG (WebFetch summaries). Nothing was executed. Labels: [V] verified in files I opened, [S] from a WebFetch summary (small-model relay), [U] unverified.

## 1. The exact question
- README: "a mathematical, objective approach to defensive positioning"; a "completely generalisable framework for finding the optimal defensive player positions for any arbitrary complex surface, provided it can be computed from a tracking frame"; coach can input a tactic (e.g. press more, risk space behind) and see where players "should be" [V].
- Blog: "Is there a way to optimise defensive positioning, and make it understandable for a coach?" [S].
- So it is a tool/engine question (optimiser given an objective), not an empirical question about what defences do or what predicts danger. He says himself the choice of objective is the unsolved part [V notebook cells 24, README conclusion].

## 2. Data used and how
- One match only: SkillCorner open data match 1886347 (Auckland FC is the attacking "green" team in the demo), loaded via kloppy `skillcorner.load(... tracking_extrapolated.jsonl ...)` then `databallpy.get_game_from_kloppy`; first 500 frames in notebook, 2000 in the Streamlit app [V].
- Exactly ONE frame (frame 210, a build-up moment: attacking LCB about to pass to LB) is optimised and shown. Velocities from databallpy `add_velocity`; possession from `add_individual_player_possession` [V].
- No events, no phases-of-play file, no dynamic events used [V: grep for phase/transition/counter/period in src and README returns nothing]. The README says "ten games" are available; only one is touched.

## 3. Objective function
- Weighted pitch control (xTWPC), hand-built [V annealer.py compute_objective]: Gaussian-influence team model from DataBallPy (`get_team_influence`, Fernandez and Born style [S docs]) on a 106x68 grid. Attacker influence is precomputed once (attackers frozen). Score = sum over grid cells of xT[cell] * sigmoid(100*(defInfluence - attInfluence)) (steep sigmoid, "more binary"). Note the sigmoid is applied with d=100 per code comment; exact scaling is inside databallpy `sigmoid` [U].
- xT: a static pre-built Premier League xT grid (`src/xTArray.pkl`, from karun.in blog per notebook cell 12), flipped for the attacking direction. Not learned, not A-League, not conditioned on game state [V]. In DataBallPy it became `models/open_play_xT.npy`, rescaled by `zoom` [V].
- Pressure: mean DataBallPy `get_pressure_on_player` (0-100 per attacker, d_front=9) over a chosen set of attackers (all outfield attackers by default; he chose 4 named players in the demo) [V].
- Combination: plain weighted sum, `wpc_weight*xTWPC + press_weight*meanPressure`. Demo used 1 and 0.05 (README/blog name no weights; I read 0.05 in notebook cell 20). Weights are arbitrary, no sensitivity analysis [V].
- Not in the objective: DAS (accessible-space library). He got it working in the optimiser but dropped it as too slow; it is used only to visualise leaks after the fact [V cells 18, 21]. Passing lanes, line height, compactness: future work only.
- Goalkeeper: excluded from moved players in his repo (NON_GK_POSITIONS, with comment "note this is unreliable") [V]; the DataBallPy port moves "all players of the team not in possession" including GK by default [V].

## 4. Optimisation procedure and constraints
- Simulated annealing, one random defender per iteration, uniform perturbation up to 0.2 (code default; README says "0.5 yards, say" and Streamlit default 0.5, so documentation is inconsistent) in x and y [V]. Single-player moves only; joint moves arise only by accumulating many single moves (README claims it "captures multi-player movements" - true only in that sense).
- Schedule: T0 = -100/ln(0.5) ~ 144, geometric cooling 0.9 per iteration, so T is ~0 after ~150-200 iterations; most of a 1000-2000 iteration run is effectively greedy hill-climbing. Early stop if no best-score change in 200 iterations [V].
- Implementation quirks [V, my reading, not stated by him]: initial best_score = 0 rather than the score of the starting frame; Metropolis test compares to best_score, not current score; the objective is never reported for the original frame under the same objective (notebook prints raw pitch control 3691 and xT-weighted PC 127.5 for the original, then "best score 199.6" for the sigmoid-based objective: not comparable numbers, so no before/after gain is actually reported). Original has a possible bug: his app.py passes `max_distance_perturbation` to Annealer which does not accept it, so the Streamlit app as committed would error [V].
- Reachability: time-to-intercept from Pleuler's handbook, measured from the ORIGINAL position and velocity of each player (not from the last accepted position), so the bound is on total displacement from the real position [V]. Parameters: his notebook uses reaction 0.1 s, max speed 5 m/s, TTI budget 1 s (cell 14 uses 2 s) [V]. The DataBallPy port has default reaction_time 0.7 s (docs page shows 0.1) [V code, S docs]; with 0.7 s and a 1 s budget the allowed displacement is roughly 1.5 m, which is tiny. The TTI formula's turning term is `speed*angle/pi` (units are m/s, added to seconds) - inherited from the handbook, dimensionally dubious [V, my observation].
- No constraints on: team shape, offside line, ball-side shift, collision between teammates, attackers' reaction (static), minimum separation, total movement budget, number of players moved (all 10 outfield can move) [V].

## 5. Validation and ablations
- None quantitative. The evidence is 3 side-by-side pitch plots of one frame (original; xTWPC-optimised; xTWPC+pressure) plus DAS/AS numbers before and after (DAS 0.05 -> 0.05?, AS 2887 / 2677 m2 shown in titles) [V cell outputs partially: titles show "DAS 0.05" and "DAS 0.07" for the two optimised versions; the original's title was not in text output - [U]].
- Honest finding in his own notebook: optimising xTWPC alone opens holes in the centre (worse around attacker 22) and DAS goes up slightly (0.05 -> 0.07 with pressure term) i.e. his optimum is not better on his own leak metric [V]. He frames this as "metric choice" limitation. No comparison against what the real defence did next, no outcome link, no repeat across frames/teams/matches, no stochastic repeat variance (he notes you must re-run until it finds a solution) [V cell 14 comment].
- Blog also reports no quantitative validation [S].

## 6. Missing / extrapolated tracking
- Not handled at all. He loads the `tracking_extrapolated` file and treats every position and velocity as observed; no filter on detection, no uncertainty, no frame quality check [V: no match in code]. His chosen frame happens to be an early frame of the match. Velocities from extrapolated positions feed the TTI constraint directly, so extrapolated (linear/flat) players get misleading reachability. Unstated limitation.

## 7. Game states / phases
- None. The only state used is `team_possession` on the frame (to decide who defends and to flip xT). The demo frame is an opposition build-up in the defending team's half. No transition, no counter-attack, no rest-defence, no set piece (set pieces listed as future work [S]). Tactical context (score, minute) is future work: coach picks the risk trade-off [V cell 24].

## 8. Reproducibility, README, video, licence
- Repo `amarshah1999/analytics_cup_research`: ONE commit (7cc2fff, 2026-03-01, "Implement Time To Intercept"), which postdates the 5 Feb 2026 final, so history of the submitted version is not visible (possibly squashed or a later update) [V commit; U on why].
- README is about 540 words, one figure, structured Intro/Methods/Results/Conclusion; notebook is the real write-up and runs on single frame; requirements.txt unpinned (pandas, numpy, databallpy, kloppy, accessible-space, matplotlib; streamlit not listed though app.py needs it) [V].
- Data pulled over HTTP from SkillCorner/opendata GitHub, no local data needed; random seed not set in the original (set via random_state in DataBallPy) [V].
- Video: none in the repo/README [V]; the competition page lists GitHub links only, per our earlier note; any pitch video is [U].
- Licence: MIT file with "Copyright (c) 2025 PySport" (template, not his name) [V].
- Tests: none in his repo [V]. DataBallPy has an optimization test directory [V exists, content not read].

## 9. DataBallPy contribution
- CHANGELOG V0.8.0 (10/08/2026): "Added simulated annealing optimization algorithm for different objectives (by amarshah1999)" [S]. README lists him as contributor, no detail [S].
- In the cloned main branch, `databallpy/optimization/` has four files (objectives, constraints, simulated_annealing, optimization; ~540 lines) [V]. It is a refactor of his repo: `ObjectiveTerm`/`Constraint`/`OptimizationAlgorithm` abstract classes; `WeightedPitchControlObjective`, `PressureObjective`, `TTIConstraint`, `SimulatedAnnealing`, wrapper `optimize_tracking_frame(...)` with `defending_players_to_optimize`, `patience`, `random_state` [V]. Same algorithm, same objective maths, same quirks (best_score start at 0, acceptance vs best), plus seeding, early stopping, clip on exp overflow, stationary-player edge case in TTI [V].
- Bug in the port that I noticed: in `perturbation`, the `return input_frame` sits inside the `for` loop body so it works only because one player is sampled [V, harmless today].
- DataBallPy README names Tracab/Metrica/Inmotio, not SkillCorner; SkillCorner enters via kloppy as in his demo [S]. The merge PR itself was not found in the PR search (search filtered on "optimi" showed only older sync PRs) [S/U]; a LinkedIn snippet says v0.8.0 ships it [S via search, third-party].

## 10. Limitations
Stated by him: choice of objective is the main limitation and optimising PC+pressure "probably not enough"; DAS too slow to recompute; opposition static; SA is inexact; non-linear so no LP; small data (10 games) so no ML [V/S]. Future work: DAS, per-player pressing weights, passing-lane blockage, adversarial equilibrium, coach-in-the-loop, attacking use, PSO, set pieces [V/S].

NOT stated (my reading):
1. Objective is not validated against any outcome; "optimal" means optimal under two hand-built surfaces, one of which (xT) is a static Premier League grid.
2. Single frame, single match; no distribution of results, no seed variance.
3. Static opposition and static ball: pitch control and pressure computed against attackers frozen at t, but real defenders have a 0.5-2 s horizon; his own 1 s TTI means the answer is "where should they be in 1 s if attackers did not move".
4. Extrapolated/unobserved tracking ignored (section 6).
5. Reachability is per-player independent, no joint feasibility (collisions, line coordination) and the original TTI is unit-inconsistent and parameter-sensitive (0.1 vs 0.7 s reaction changes allowed move from ~4.5 m to ~1.5 m).
6. No before/after score on the same objective reported in the notebook.
7. Optimised frame is a position snapshot; no trajectory, no claim that the defence could actually get there.
8. Pressure term uses all attackers or hand-picked ones; weights hand-tuned.
9. His own DAS check suggests the optimiser trades one hole for another.

## Comparison with our proposed project

Our idea: define rest defence (structure behind the ball at possession loss) as a quasi-controlled setting; learn a model of counter-attack danger from tracking at the moment of loss; generate reachability-constrained counterfactual defender positions; optimise solidity.

### Genuine overlap
- Counterfactual defender relocation under a reachability (time-to-intercept style) constraint with a stochastic optimiser: the same mechanism class, and the 'optimise defenders in one frame to improve a score' headline. A judge who knows his entry will see this immediately. Using SA and a TTI constraint would be re-doing his method; DataBallPy now ships it under MIT, so we may reuse and must cite.
- Using a pitch-control/space surface inside the objective (if we do), and a coach-facing 'what should they do' framing.
- Same data limits (open-data A-League/SkillCorner, 10 or 20 matches).

### Genuinely different (verified absences in his work)
- Question: ours is empirical (what predicts counter danger after loss) vs his engineering (an optimiser). He has no outcome, no phase, no events.
- Learned objective: his xT and pitch control are hand-built and static; a learned danger model from tracking at the loss moment would replace the arbitrary weights he admits are the weak point. This directly addresses his stated #1 limitation, though he lists 'machine learning to translate tactics into weights' only as a vague future item.
- Phase: transition/rest defence is untouched by him (his demo is a settled build-up). Our quasi-controlled setting (the loss moment, attackers' initial conditions) is conceptually new relative to him.
- Validation: real outcomes, many frames, ablation (e.g. does our learned objective beat his xTWPC+pressure as a predictor?). He has none.
- Data quality: we can propagate extrapolation; he ignores it.
- Dynamics: if we simulate counter-attack evolution rather than freezing attackers, we cross his stated 'static opposition' limit.

### Risks and honest assessment
- Optimising step is not novel. If the optimiser is the centrepiece, a judge would say 'Shah did this and won; DataBallPy has it'. The optimiser must be a supporting component (reuse his module via DataBallPy or a simple variant) and the headline must be the learned danger model plus validation.
- The danger model is the real risk to us: with 20 matches, counter-attack danger labels (shot or xT-like outcome within N seconds) are sparse; likely a few hundred loss events with very few shots. A learned model may be weak, and 'counterfactual' recommendations from a weak model will be dismissed. Counterfactuals from an observational model are not causal (confounding: teams that lose the ball in bad spots, also with weaker rest defence). Must be stated.
- Reachability: his TTI works per player from original position/velocity; extrapolated velocities are unreliable, so we should handle that ourselves.
- Judges' likely remarks: Relevance high (defensive positioning, very on topic). Methodology could beat his (validation, uncertainty) if executed; weaker if the model is overfit. Originality: moderate to good if the framing is 'learned, outcome-validated, transition-specific' and clearly positioned as extending his optimiser; low if it looks like SA plus a different objective. Open-source: reuse of DataBallPy raises compatibility; DataBallPy has no stated SkillCorner support [S], so our adaptor/code is something we must supply. Communication: 1000 words, 2 figures - the story 'we learn what makes rest defences leak and what small moves would have helped' is clear.
- Not flattering either side: his entry won on a clear, usable tool and good communication despite zero validation; that suggests judges reward clarity and usefulness, and our added rigour is not guaranteed to outweigh a more complex story.

## Recommendation (for decision, not decided)
Keep: transition-specific framing, learned danger model, validation on real outcomes, extrapolation awareness. Demote: SA to a thin, cited layer (reuse `databallpy.optimization.SimulatedAnnealing` pattern or a short own implementation), and benchmark it against his objective (xTWPC + pressure) so the comparison is explicit and fair.
