# Video outline (max 3 min)

Rewritten 2026-12-16 around "the race" after Mahmoud's pushback (common knowledge; the cards look like counter-attacks). These are bullets for Mahmoud to turn into his own words. The brief asks for: what we did, why this problem, how we approached and solved it, implications and open-source potential. Budget: about 420 spoken words (about 140 per minute). Every number is in `readme_numbers.md` with its label. Visuals come only from our own figures and tracking (no broadcast footage).

**One sentence to build around:** every coach says "track the runner"; the data shows how often it doesn't happen, when it is lost, and that being near him is not enough.

## 0:00-0:20 Why this problem (about 45 words)
- On screen: title "Who should you pick up?" over the figure 2 pitch.
- A third of the goals in these 20 A-League matches came within 10 s of an open-play cross: 22 of 66, from 482 crosses.
- Every coach says "track the runner". We asked when that breaks down, and whether you can see it coming.

## 0:20-0:40 What we did (about 50 words)
- On screen: tracking dots of one cross (the figure 2 pitch).
- SkillCorner broadcast tracking: every open-play cross, every attacker running in, every defender.
- We wrote the definitions and tests down before looking at the results, and kept 10 of the 20 matches back for one final test.

## 0:40-1:05 Step 1: the cross finds the runner (about 60 words)
- On screen: figure 1, left panel.
- Our first test failed, and we report it: being free at the cross does not get you picked out (38% vs 38%).
- Speed does: 11% under 2 m/s, 55% above 6 m/s, and the same on the 10 matches held back until the end.
- So the cross goes to the runner whether he is marked or not. Marking does not stop the cross; it decides who wins the ball.

## 1:05-1:45 Step 2: it is a race, and you can see it a second before (about 95 words)
- On screen: figure 1, right panel; then the figure 2 pitch with the defenders' arrows.
- As the ball goes wide, nearly the whole defence runs back towards goal (8 of 10 outfield defenders in the median cross), alongside the attackers running in. Picking a runner up is a race to the space in front of him.
- A second before the cross, two crosses in three have a runner with nobody between him and the goal within 4 m.
- If the cross finds him: he wins the ball 40% of the time, against 17% when he was marked. If a defender wins the race by the cross: 24%.
- Being near him is not enough: a defender close by but on the wrong side is worth almost nothing (36% vs 42% with nobody near).

## 1:45-2:20 The tool on one cross (about 75 words)
- On screen: figure 2 (Moreno card), arrows appearing one at a time if possible.
- Auckland against a set low block. Moreno runs in at 5.9 m/s; nobody is goal-side within 5 m. The tool names Adamson: a 1.9 m change of course in that second. Nobody does it; the cross finds Moreno; shot, xG 0.32.
- A third of the free runners are already out of every defender's reach a second before: that race was lost when the ball went wide.

## 2:20-2:40 How far to trust it (about 50 words)
- On screen: short list.
- Step 1 passed a test on matches held back until the end. Step 2 uses all 20 matches, so it is exploratory. It holds at 3-5 m, 0.7-1.5 s before, with only well-tracked players, and against settled defences (not a counter-attack effect).
- Twenty matches: associations, not proof. We only see the last second, not the earlier cat-and-mouse.

## 2:40-3:00 Implications and open source (about 45 words)
- On screen: the review table and the repo with `python run_all.py`.
- For coaches (Mahmoud's wording): start the race when the ball goes wide; win the space in front of the runner, not just get close; the runner is the danger, not the man standing still. And a list of every runner left free, with the defender best placed to take him.
- Open source: one command reproduces everything; next steps: body orientation, more matches, corners.

## Visuals to prepare
- Figure 1 and figure 2 (done; figure 2 now says "against a low block, all 10 outfield defenders running back").
- Optional, not built: a 2-second tracking replay of the Moreno cross (dots moving, the zone and the arrow appearing) shows the race better than a still. About an hour to build from our own tracking.
- Not used: step 17 (danger and switching) and its cards; they stay in the repo as exploratory.
