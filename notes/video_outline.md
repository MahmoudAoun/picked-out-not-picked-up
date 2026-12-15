# Video outline (max 3 min)

Drafted 2026-12-15 as bullets for Mahmoud to turn into his own words. The brief asks for: what we did, why this problem, how we approached and solved it, implications and open-source potential. Budget about 420 spoken words (about 140 per minute). Every number is in `readme_numbers.md` with its label. Visuals come only from our own figures and tracking (no broadcast footage).

## 0:00-0:20 Why this problem (about 45 words)
- On screen: title "Who should you pick up?" over a frame of the Moreno cross (figure 2, pitch only).
- A third of the goals in these 20 A-League matches came within 10 s of an open-play cross: 22 of 66, from 482 crosses.
- In the box there are more attackers than defenders. Every defender has to choose whom to stay with, and he chooses before the ball arrives.

## 0:20-0:40 What we did (about 50 words)
- On screen: tracking dots of one cross (the figure 2 pitch), then the two-step outline.
- SkillCorner broadcast tracking: every open-play cross, every attacker running in, every defender.
- We wrote the definitions and tests down before looking at the results, and kept 10 of the 20 matches back for one final test.

## 0:40-1:10 Step 1: the cross finds the runner (about 70 words)
- On screen: figure 1, left panel.
- Our first test failed, and we report it: being free at the cross does not get you picked out (38% vs 38%).
- Speed does: 11% under 2 m/s, 55% above 6 m/s, and the same on the 10 matches held back until the end.
- Instruction: **the runner is the danger, not the man standing still.**

## 1:10-1:50 Step 2: a second before, you can see who will be free (about 90 words)
- On screen: figure 1, right panel.
- No hindsight: each cross is judged from the picture a defender has a second before the ball is played, while he can still do something.
- Runners with nobody goal-side within 4 m at that moment, who the cross then finds: 46% win the ball if still free, 17% if they had been marked.
- If a defender gets to him by the cross, 24%. Getting there late still works.
- Instruction: **every runner needs someone goal-side before the cross; the nearest defender takes him.**

## 1:50-2:25 The tool on one cross (about 80 words)
- On screen: figure 2 (Moreno card), arrows appearing one at a time if possible.
- Moreno runs in at 5.9 m/s and nobody is goal-side within 5 m. The tool names Adamson: pick him up, a 1.9 m change of course. Nobody does; the cross finds Moreno; shot, xG 0.32.
- A third of the free runners are already out of every defender's reach a second before (e.g. the Goodwin goal, gallery card).
- Instruction: **pick him up early, when the ball goes wide.**
- (Optional, only if labelled post hoc: out-of-reach runners won the ball 66% vs 30%.)

## 2:25-2:45 How far to trust it (about 45 words)
- On screen: short list.
- Step 1 passed a test on matches held back until the end. Step 2 uses all 20 matches, so it is exploratory. It holds at 3-5 m, from 0.7 to 1.5 s before the cross, and with only well-tracked players.
- Twenty matches: these are associations, not proof, and no team rankings.

## 2:45-3:00 Implications and open source (about 40 words)
- On screen: the review table and the repo with `python run_all.py`.
- For coaches: three instructions and a list of every runner left free, with the defender best placed to take him, ready to clip for the players.
- Open source: one command reproduces everything; the functions need only tracking and cross frames. Next steps: body orientation, more matches, corners.

## Visuals to prepare
- Figure 1 and figure 2 (done). The Goodwin goal card (`figures/gallery/goal_1.png`) if the out-of-reach point is used.
- Optional, not built: a 2-second tracking replay of the Moreno cross (dots moving, the zone and the arrow appearing) would show "a second before" better than a still. About an hour to build from our own tracking.
