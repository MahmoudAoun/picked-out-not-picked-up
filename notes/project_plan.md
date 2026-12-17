# Who should you pick up? Project plan

Status as of 2026-12-15 (evening, after the rebuild without hindsight). Deadline **Saturday 19 December 2026, 08:00 UTC / 09:00 CET** (confirmed by Mahmoud 17 Dec; Wednesday was not a day off). Single author: Mahmoud Aoun.
Companion notes: `crosses_definitions.md` (pre-registered definitions and tests; free runners FR1-FR9), `decisions.md` (dated log of every decision and result), `readme_numbers.md` (every README number with its label and source), `research/originality_check_2026-12-15.md` (competitors). Earlier versions of this plan (priority rule plus a hindsight optimiser) are in git history.

## 0. Problem definition (agreed 2026-12-14, solution reframed 2026-12-15)
**Title (from 17 Dec):** Picked Out, Not Picked Up. Subtitle: Marginal gains in the race to the runner (Mahmoud, 17 Dec). Earlier: Who should you pick up? Defending crosses before the ball arrives.

**The problem.** In the second before a cross, each defender in the box chooses whom to stay close to, and there are more attackers and spaces than defenders. In our 20 A-League matches, 482 delivered open-play crosses were followed within 10 seconds by 120 shots and 22 of the 66 goals (a third).

**What we found.** A cross is defended before the ball arrives:
1. **The cross finds the runners arriving at speed** (passed its pre-registered held-out test). Picked-out rate 11% under 2 m/s, 55% over 6 m/s; being free at the cross does not matter (K1, failed test). A standing attacker at penalty-spot distance is picked out 18% of the time, a running one 55% (exploratory).
2. **A second before the cross, you can see who will be free** (exploratory). Picked-out runners with no goal-side defender within 4 m a second before win the ball 40% of the time, vs 17% when marked. If a defender gets to him by the cross, 24%; if not, 46%. For 68% of these runners a defender could have got there with a change of course defenders make 95% of the time; for 32% nobody could, a second before.

**The solution.** Instructions for your own defenders, from what they could see while they could still act (no hindsight): (1) every runner needs someone goal-side before the cross, the nearest defender takes him even if that means leaving a standing man; (3) pick him up early, when the ball goes wide; (4) the runner is the danger, not the man standing still. A review tool lists every runner unmarked a second before the cross, names the best-placed defender and the instruction, and shows what followed, so coaches can show players their own crosses.

**Success means:**
1. Step 1 holds on held-out matches (done: H1).
2. Step 2 is reported with its sensitivity (R 3/4/5 m, 0.7/1.0/1.5 s, zone 5/6/7/10 m, well-observed only) and labelled exploratory.
3. Everything reproduces from one command in a clean environment.

**Not in scope:** rest defence, corners and set pieces, ranking teams, body pose beyond a first look (2 matches, step 19; in since 17 Dec).

## 1. Evidence so far
| Step | Result | Status |
|---|---|---|
| Rest defence (gate 1) | Back four observed 22% after high losses | Dropped |
| Gates G1-G6 | Own cross detector failed (recall 0.40); runners, observation, xG (AUC 0.74), pairing, separation pass | Done |
| K1: free at the cross → picked out? | No: 37.9% vs 37.6% | Failed, reported as a finding |
| H1: the run → picked out | Held-out log-loss gain +0.044 [+0.021, +0.070]; AUC 0.63 → 0.70 | **Passed (held out)** |
| H2: separation → wins the ball | +0.14 per SD [−0.08, +0.34] | Not confirmed |
| H3: blind side | +0.02 [−0.18, +0.26] | No effect |
| Priority rule (PC1-PC12) | xG per cross +0.016 [−0.001, +0.034] | Inconclusive, kept for the record |
| Danger left open a second before (DS7, step 17) | xG per cross +0.022 [+0.007, +0.038] | Passed, exploratory; gone at 3 m; README use not decided |
| Hindsight optimiser (AO1-AO10) | 38% → 14% with hindsight, about 29% without | Dropped (uses hindsight) |
| Free runners a second before (FR1-FR9) | See section 0 | Exploratory (all 20 matches) |

## 2. Method pipeline (`python run_all.py`)
1. Data: SkillCorner tracking, dynamic events, phases (`src/data/loading.py`).
2. Crosses, runners, duels, xG model and gates (03); K1, discovery, goals, confirmation, tables (04-08); funnel and outcome helpers (09, `src/features/crosses.py`); runners vs standing players (10); priority check (11).
3. Free runners (16, `src/features/free_runners.py`): runners a second before the cross from tracking; marked / wrong side / free; picked up by the cross or not; best-placed defender from his momentum and observed reach; instruction; what followed; review table.
4. Danger a second before (17, exploratory): threat, forecast arrival, danger, best single and coordinated moves, each defender's man, what followed; review table.
5. Body pose, a first look (19, 2 matches): was the free runner in the best-placed defender's view? Pose card for the video.
6. Figures: figure 1 (12), figure 2 runner card (14); gallery cards with `--gallery` and `--danger`.

## 3. README figures (budget: 2 figures/tables)
1. **Figure 1:** picked-out rate by speed at the cross (discovery vs held-out) next to won-the-ball rate of picked-out runners by the picture a second before (marked / unmarked, picked up by the cross / unmarked, still free).
2. **Figure 2:** runner card, N. Moreno, Auckland FC vs Macarthur FC, 54:53 (Mahmoud's choice): the picture a second before, the runner's goal-side zone, the best-placed defender's arrow, what followed.

## 4. Competition criteria
| Criterion | What we show |
|---|---|
| Relevance | A third of the goals follow crosses; instructions a coach can give his own defenders |
| Methodology | Pre-registration, discovery/confirmation split, failed tests reported (K1, H2), no hindsight in the instructions, observation checks, sensitivity |
| Originality | No other public Analytics Cup entry on crosses found (15 Dec); movement finding tested on held-out matches; reach measured from observed movement |
| Communication | Two figures, a 3-minute video around one runner card |
| Open source | Functions that need only cross frames plus tracking, tests, one command, a review table coaches can use |

## 5. Timeline
| Day | Work |
|---|---|
| Tue 15 | Rebuild done: step 16, both figures, pipeline, notes; step 17 (danger a second before) run, not yet in the README |
| Wed 16 (late) | Clean-environment test passed (00:37); pose case study on branch `pose-look`. 30-40 min: decisions (pose, review note, region) and the README opening |
| Thu 17 (evening) | Body pose decided in, as a first look; `pose-look` merged. Mahmoud writes the README from `readme_skeleton.md` and the video script from `video_outline.md`; Claude checks every number, label and word count; GitHub repo created (private) **with Mahmoud's OK**; optional replay clip |
| Fri 18 (evening) | Mahmoud records and uploads the video (≤ 3:00); Claude freezes the repo: final run and fresh-clone test of the final commit (OK needed: reruns 07 in the copy); tidy (reword mentions of the private review note); push, make public **with Mahmoud's OK**; submit (Europe region) |
| Sat 19 before 09:00 CET | Buffer only |

## 6. Risks and fallbacks
| Risk | Mitigation / fallback |
|---|---|
| The 4 m line was chosen after seeing the data | Sensitivity at 3 and 5 m; labelled exploratory |
| A runner left free may be one the defence chose to leave | Stated as a limit: association, not proof that picking him up stops the chance |
| Runner definition misses a quarter of SkillCorner's tagged runners | 7 m zone chosen before outcomes; tagged-runner check reproduces the same pattern |
| Extrapolated positions | Well-observed-only sensitivity reported |
| `figures/` is in `.gitignore` | The two README figures are un-ignored; regenerated by `run_all.py` |
| Title close to `ahmadelbabaa/analytics-cup-2` ("Who should have picked him up?") | Mahmoud's call |
