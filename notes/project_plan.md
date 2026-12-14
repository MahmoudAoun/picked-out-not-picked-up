# Who should you pick up? Project plan

Status as of 2026-12-14 (rewritten after the confirmation run). Deadline **Friday 18 December 2026**. Single author: Mahmoud Aoun.
Companion notes: `crosses_definitions.md` (pre-registered definitions and tests, including the priority check PC1-PC12), `decisions.md` (dated log of every decision and result), `research/originality_check_2026-12-08.md` (competitors and literature). The previous version of this plan (two-stage model plus an xG-prevented assignment) is in git history.

## 0. Problem definition (agreed 2026-12-14)
**Title:** Who should you pick up? Defending crosses before the ball arrives.

**The problem.** In the second before a cross, each defender in the box chooses whom to stay close to, and there are more attackers and spaces than defenders. Defenders usually guard zones or the attacker standing closest to goal. In our 20 A-League matches, 482 delivered open-play crosses were followed within 10 seconds by 120 shots and 22 of the 66 goals (a third).

**What we found.** A cross is defended before the ball arrives:
1. **The crosser picks movement, not position or space** (confirmed on 10 unseen matches). Runners arriving at speed are picked out far more often (11% under 2 m/s, 55% over 6 m/s); being free at the cross does not matter (K1). A standing attacker at the penalty-spot distance is picked out 18% of the time, a running one 55% (all 20 matches, exploratory).
2. **Danger comes from leaving that runner with nobody near** (exploratory). Tight (≤ 2 m) and loose (2-4 m) marking look the same; runners with no goal-side defender within about 4 m win the ball 55% of the time and scored 11 of the 14 runner goals. The confirmation test of a smooth separation effect (H2) failed.
3. **After the ball is received, pressure barely matters** (exploratory). In good spots, a defender within 2 m does not change the shot rate (75% vs 77%) or the xG produced.

**The solution.** A priority rule and a tool that checks it: at the cross, rank attackers by their chance of being picked out (movement-based model), and make sure the top threat has a goal-side defender within about 4 m. The tool flags every cross where the rule was broken, says why (nearest defender covering a lower threat, covering space, or nobody near) and what followed (xG, shots, goals), so analysts do not have to rewatch every cross conceded.

**Success means:**
1. The threat ranking holds out of sample (held-out AUC; top threat is the actual target more often than chance).
2. The check is reported with its sensitivity (R = 3, 4, 5 m) and with honest labels: confirmed (step 1), exploratory (steps 2-3 and the rule's link to xG).
3. Everything reproduces from one command in a clean environment.

**Not in scope:** rest defence, corners and set pieces, ranking teams, pose (future work: two pose matches give about 10 usable picked-out moments).

## 1. Evidence so far
| Step | Result | Status |
|---|---|---|
| Rest defence (gate 1) | Back four observed 22% after high losses | Dropped |
| Gates G1-G6 | Own cross detector failed (recall 0.40); runners, observation, xG (AUC 0.74, calibrated), pairing, separation pass | Done |
| K1: free at the cross → picked out? | No: 37.9% vs 37.6% | Failed, reported as a finding |
| H1: the run → picked out | Held-out log-loss gain +0.044 [+0.021, +0.070]; AUC 0.63 → 0.70 | **Confirmed** |
| H2: separation → wins the ball | +0.14 per SD [−0.08, +0.34] (discovery +0.64) | Not confirmed |
| H3: blind side | +0.02 [−0.18, +0.26] | No effect |
| Funnel, runners vs standing players, after reception | See problem definition | Exploratory (all 20 matches) |

## 2. Method pipeline
1. Data: SkillCorner tracking, dynamic events, phases (`src/data/loading.py`).
2. Crosses, candidates and labels: SkillCorner `cross_receiver` runs and `passing_option` events (`src/features/crosses.py`).
3. Features at the cross: position, speed, closing speed, goal-side defender distances (`run_features`, `duel_frames`, `duel_summary`).
4. Threat model: P(picked out), leave-one-match-out (PC3).
5. Coverage and diagnosis (PC5-PC7).
6. Outcomes: own xG model (`src/models/xg.py`), shots and goals within 10 s (PC8).
7. Outputs: two README figures, cross cards and the table of broken-rule crosses; one entry point reproduces all numbers.

## 3. README figures (budget: 2 figures/tables)
1. **The three steps**: picked-out rate by speed at the cross (discovery vs held-out) next to won-the-ball rate by distance to the nearest goal-side defender.
2. **A cross card**: one real cross where the rule was broken, with threat scores, the 4 m circle and what followed. Plus one sentence on how often the rule is broken and the xG difference.

## 4. Competition criteria
| Criterion | What we show |
|---|---|
| Relevance | A third of the goals follow crosses; a concrete coaching decision (whom to stay close to) |
| Methodology | Pre-registration, discovery/confirmation split, two failed tests reported (K1, H2), held-out validation, observation checks, sensitivity |
| Originality | First Analytics Cup work on defending crosses; movement-over-position finding; priority rule tested on tracking |
| Communication | Two figures, a 3-minute video around one cross card |
| Open source | Functions that need only cross frames plus tracking, tests, one command, a review table analysts can use |

## 5. Timeline (evenings Mon, Tue, Thu; Wednesday off)
| Day | Work |
|---|---|
| Mon 14 | Framing agreed; priority check pre-registered (PC1-PC12); plan rewritten; work committed |
| Tue 15 | Build the check, the two figures and the single entry point; Mahmoud reviews results |
| Wed 16 (day off) | Mahmoud writes README prose and the video script; Claude runs the clean-environment test |
| Thu 17 | Mahmoud records the video; final review; repo made public with Mahmoud's OK |
| Fri 18 | Submit (buffer) |

## 6. Risks and fallbacks
| Risk | Mitigation / fallback |
|---|---|
| Broken-rule crosses look dangerous partly by construction (R chosen after seeing the data) | Definitions fixed before outcomes; sensitivity at 3/4/5 m; reported as association |
| Threat model on all candidates is weaker than on tagged runners | Report its held-out AUC; fall back to tagged runners only (confirmed population) |
| `received` mixes defending with poor crosses | Main outcome is xG per cross, not `received` |
| Standing attackers may be standing because they are already marked | Stated as a limit; the rule is about priority, not abandoning players |
| Tuesday's build slips | Ship the three-step finding with figure 1 and a cross card drawn by hand from the analysis; the check becomes future work |
| `figures/` is in `.gitignore` | Commit the two README figures (or generate them from the entry point) before making the repo public |
| Hidden competitor on crosses | Our edge is the tested movement finding and the check, not the topic |
