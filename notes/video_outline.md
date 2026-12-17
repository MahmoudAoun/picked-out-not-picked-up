# Video outline (max 3 min)

Rewritten 2026-12-16 around "the race" after Mahmoud's pushback (common knowledge; the cards look like counter-attacks). 17 Dec: body pose moment added (1:32-1:50, same place as README section 5), other segments trimmed to make room. These are bullets for Mahmoud to turn into his own words. The brief asks for: what we did, why this problem, how we approached and solved it, implications and open-source potential. Budget: about 410 spoken words (about 140 per minute, a little under 3:00 to leave a margin). Every number is in `readme_numbers.md` with its label. Visuals come only from our own figures and tracking (no broadcast footage).

**One sentence to build around:** every coach says "track the runner"; the data shows how often it doesn't happen, when it is lost, and that being near him is not enough.

| Segment | Time | Words | Change on 17 Dec |
|---|---|---|---|
| Why this problem | 0:00-0:17 | 40 | −3 s, −5 words |
| What we did | 0:17-0:35 | 40 | −2 s, −10 |
| Step 1 | 0:35-0:57 | 50 | −3 s, −10 |
| Step 2 | 0:57-1:32 | 80 | −5 s, −15 |
| **Body pose, a first look** | 1:32-1:50 | 40 | new, +18 s |
| The tool on one cross | 1:50-2:20 | 70 | −5 s, −5 |
| How far to trust it | 2:20-2:40 | 45 | −5 words |
| Implications and open source | 2:40-3:00 | 45 | unchanged |
| **Total** | 3:00 | **410** | |

## 0:00-0:17 Why this problem (about 40 words)
- On screen: title "Who should you pick up?" over the figure 2 pitch.
- A third of the goals in these 20 A-League matches came within 10 s of an open-play cross: 22 of 66, from 482 crosses.
- Every coach says "track the runner". We asked when that breaks down, and whether you can see it coming.

## 0:17-0:35 What we did (about 40 words)
- On screen: tracking dots of one cross (the figure 2 pitch).
- SkillCorner broadcast tracking: every open-play cross, every attacker running in, every defender.
- We wrote the definitions and tests down before looking at the results, and kept 10 of the 20 matches back for one final test.

## 0:35-0:57 Step 1: the cross finds the runner (about 50 words)
- On screen: figure 1, left panel (the numbers are on it; no need to say them all).
- Our first test failed, and we report it: being free at the cross does not get you picked out (38% vs 38%).
- Speed does: 11% under 2 m/s, 55% above 6 m/s, and the same on the 10 matches held back until the end.
- So the cross goes to the runner whether he is marked or not. Marking does not stop the cross; it decides who wins the ball.

## 0:57-1:32 Step 2: it is a race, and you can see it a second before (about 80 words)
- On screen: figure 1, right panel; then the figure 2 pitch with the defenders' arrows.
- As the ball goes wide, nearly the whole defence runs back towards goal, alongside the attackers running in (on screen, not spoken: 8 of 10 outfield defenders in the median cross). Picking a runner up is a race to the space in front of him.
- A second before the cross, two crosses in three have a runner with nobody between him and the goal within 4 m.
- If the cross finds him: he wins the ball 40% of the time, against 17% when he was marked. If a defender wins the race by the cross: 24%.
- Being near him is not enough: a defender close by but on the wrong side is worth almost nothing (36% vs 42% with nobody near).

## 1:32-1:50 Body pose, a first look (about 40 words)
- On screen: `figures/gallery/pose_looked.png`, pitch side only (the text panel is too long to read in 18 s), with a tag "first look: 2 matches". Sydney FC vs Adelaide United, 74:28: Segecic runs in at 7.4 m/s; Kikianis is 2.4 m away on the wrong side, with Segecic in the middle of his view in 50 of 51 frames; a 0.7 m change of course would do; he never gets goal-side; the cross finds Segecic (nobody touches it within 5 s, so no chance follows: don't imply one).
- Could the defender see him? Body pose exists for 2 of our 20 matches: 52 runners unmarked a second before.
- Defenders watch the ball (about three-quarters of the time); half of these runners were behind the best-placed defender's head: a scanning problem.
- 10 were in the middle of his view and within reach, and he still didn't go, like Kikianis here: a decision problem.
- Two matches: a first look, not evidence. Say "head direction", not "eyes"; "unmarked", not "free".

## 1:50-2:20 The tool on one cross (about 70 words)
- On screen: figure 2 (Moreno card), arrows appearing one at a time if possible.
- Auckland against a set low block. Moreno runs in at 5.9 m/s; nobody is goal-side within 5 m. The tool names Adamson: a 1.9 m change of course in that second. Nobody does it; the cross finds Moreno; shot, xG 0.32.
- A third of the free runners are already out of every defender's reach a second before: that race was lost when the ball went wide.

## 2:20-2:40 How far to trust it (about 45 words)
- On screen: short list.
- Step 1 passed a test on matches held back until the end. Step 2 uses all 20 matches, so it is exploratory. It holds at 3-5 m, 0.7-1.5 s before, with only well-tracked players, and against settled defences (not a counter-attack effect).
- Twenty matches: associations, not proof. We only see the last second, not the earlier cat-and-mouse.

## 2:40-3:00 Implications and open source (about 45 words)
- On screen: the review table and the repo with `python run_all.py`.
- For coaches (Mahmoud's wording): start the race when the ball goes wide; win the space in front of the runner, not just get close; the runner is the danger, not the man standing still. And a list of every runner left free, with the defender best placed to take him.
- Open source: one command reproduces everything; next steps: body pose on more matches, corners and set pieces.

## Visuals to prepare
- Figure 1 and figure 2 (done; figure 2 now says "against a low block, all 10 outfield defenders running back").
- Pose card `figures/gallery/pose_looked.png` (done; made by step 19, so `run_all.py` regenerates it; `figures/gallery/` is not committed). Crop to the pitch for the video; the two head-direction cones (dashed 1.6 s earlier, shaded now) carry the point.
- Optional, not built: a 2-second tracking replay of the Moreno cross (dots moving, the zone and the arrow appearing) shows the race better than a still. About an hour to build from our own tracking.
- Not used: step 17 (danger and switching) and its cards; they stay in the repo as exploratory.
