# README and video: numbers to write from

Written 2026-12-15 from the outputs in `data/processed/` (step logs in `data/processed/logs/`); every number reproduces with `python run_all.py`. Budget: README ≤ 1000 words, 2 figures in total; video ≤ 3 min.

Labels: **[C]** confirmed on the 10 held-out matches · **[E]** exploratory (all 20 matches, after the confirmation run) · **[T]** pre-registered test that failed, reported as a finding · **[D]** count or description.

## Why this problem
- 20 A-League 2024/25 matches (SkillCorner tracking, events, phases of play). [D]
- 482 delivered open-play crosses were followed within 10 s by 120 shots and **22 of the 66 goals (a third)**. [D] `06`
- Shots after crosses are better chances: 0.16 xG per shot vs 0.10 for all other shots. [D] `09`
- Our own xG model (distance, angle, header, defenders in the shooting lane, keeper position): held-out AUC 0.74, 60.9 xG for 61 goals. [D] `03`

## What we found: a cross is defended before the ball arrives
**Step 1. The crosser picks movement, not space.**
- Being free at the cross does not get you picked out: 37.9% vs 37.6% for tightly marked runners. [T] K1 `04`
- Speed and closing speed predict who is picked out on matches held out until the end: log-loss gain +0.044 [+0.021, +0.070], AUC 0.63 → 0.70. [C] H1 `07`
- Figure 1, left: held-out picked-out rate 11% under 2 m/s → 55% at 6+ m/s (discovery 6% → 49%). [C] `12`
- At penalty-spot distance (6-11 m) a standing attacker is picked out 18% of the time, a running one 55%. [E] `10`

**Step 2. The danger is a picked-out runner with nobody goal-side near him.**
- Wins the ball, by nearest goal-side defender at the cross: ≤ 2 m 26%, 2-4 m 30%, 4+ m 55%. Tight and loose marking look the same. [E] Figure 1, right `09`
- **Wrong side (new, 15 Dec):** a defender within 4 m but none goal-side: wins the ball 47% vs 29% with a goal-side defender within 4 m (+19 points [+8, +30]); xG per runner 0.059 vs 0.018. Being on the wrong side is nearly as bad as nobody near (61%). [E]
- Runners with nobody goal-side within 4 m scored 11 of the 14 runner goals. [E] `09`
- A smooth "more space, more danger" effect was not confirmed on held-out matches: +0.14 per SD [−0.08, +0.34]. [T] H2 `07`

**Step 3. After the reception, pressure barely matters.**
- In good spots (47 receptions): defender within 2 m or not, shot rate 75% vs 77%, xG produced 0.21 vs 0.21. [E] `10`

## The tool: a cross review for analysts
**Who is the threat (threat ranking).** Held out by match: AUC 0.74 [0.72, 0.76]; the top-ranked attacker is the actual target 60% of the time vs 45% by chance (+0.15 [+0.10, +0.20]). [E] `11`

**Was he covered (rule: the top threat has a goal-side defender within 4 m).**
- Broken in 175 of 443 crosses (40%); 57% at 3 m, 27% at 5 m. [D] `11`
- xG per cross: kept 0.038, broken 0.054, +0.016 [−0.001, +0.034]. Right direction, not confirmed: it would take about three times the data. At 5 m +0.033 [+0.011, +0.056]; well-observed crosses only +0.007 [−0.011, +0.023]. [E] `11`

**What was possible in the last second (optimiser).**
- Defenders change course by at most about 2.2 m from where their momentum takes them in the last second (95% of 2,564 cases). [D] `15`
- Share of danger left uncovered: **38% as played → 14% with the best single change → 12% if every defender makes his own best move → 10% fully coordinated.** [E] `15`
- One change helps in 54% of crosses (84% where the rule was broken) and gets 85% of the coordinated gain. [E]
- Typical fix: the defender ends 1.3 m from where he was; his course change is bigger than 55% of real ones; 16% only had to keep running. [E]
- Kind of fix (share of the gain): wrong side 51%, near miss 39%, free runner 10%. Instruction: tighten 41%, get goal-side 36%, keep going 14%, pick him up 9%. [E]
- Same picture with SkillCorner xThreat as the danger measure: 40% → 16% → 13%. [E]
- What followed: 0.051 xG per cross when one change would have helped vs 0.036, +0.015 [−0.006, +0.038]: not confirmed. [E]
- Output: a review table of 239 crosses (defender, instruction, frame number) in `data/processed/assignment_suggestions.csv`. [D]

**Figure 2 (cross card, chosen to illustrate).** Adelaide United vs Brisbane FC, 58:23. Goodwin: 44% chance of being picked out, running at 6.1 m/s, nobody goal-side within 11 m; Burke-Gilroy 3.1 m away but on the wrong side. Instruction: Bility gets goal-side of Goodwin, a 1.2 m inside step, an easier course change than 97% of the real ones. Uncovered danger 37% → 0%. No shot followed.

## What the optimiser optimises (for the method paragraph)
Danger of an attacker = chance the cross is aimed at him × xG of a shot from where he will arrive. The optimiser minimises the danger with no goal-side defender within 4 m at the moment of the cross. It is a goal-chance proxy that assumes covering helps; how much it helps is not known, so the result is "danger left open", not goals prevented.

## Limits to state
- 20 matches, 443 checked crosses, 22 goals after crosses: associations, no team rankings.
- The 4 m line was chosen after seeing the data; much of the optimiser's gain is small moves across the 4 m or goal-side line.
- SkillCorner labels are model outputs; about 43% of player positions are extrapolated (well-observed checks reported).
- Not in scope: corners and set pieces; pose (body orientation) is future work.

## Reproduce
Python 3.12: `python -m venv .venv`, `.venv/bin/pip install -r requirements.txt` (versions pinned), then `.venv/bin/python run_all.py` from the repo root. It downloads about 2 GB, then runs 13 steps and 22 tests in about 2-3 minutes. Checked in a clean copy on 15 Dec: every number and both figures identical.
