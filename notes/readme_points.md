# README points (17 Dec): what to say, in order. Mahmoud writes the prose.

Points only, not sentences to copy. Numbers are from `readme_numbers.md` (labels there). Word budget per section in brackets, total ≤ 1,000. Body pose is in as a first look (decided 17 Dec): its 70 words come from sections 4 (200 → 160) and 7 (120 → 90).

## Title (10)
- "Who should you pick up?": defending open-play crosses with SkillCorner tracking (A-League 2024/25)

## 1. Why this problem (100)
- 482 open-play crosses in 20 matches → 22 of the 66 goals within 10 s: a third of all goals
- Shots after crosses are better chances: 0.16 xG per shot vs 0.10 for other shots
- Every coach says "track the runner"; the question: when does that break down, and can a defender see it coming?

## 2. Data and approach (150)
- SkillCorner broadcast tracking (10 fps), dynamic events, phases of play; nothing else
- Definitions and tests written down before looking at results; 10 of the 20 matches held back for one final test (run once, 10 Dec)
- No hindsight: everything the tool says uses only the picture a second before the ball is played
- Two labels in the text: "passed the held-out test" and "exploratory"

## 3. The cross finds the runner (120), Figure 1 left
- First test failed, reported: being free at the cross does not get you picked out (37.9% vs 37.6%)
- Speed does: picked out 11% under 2 m/s → 55% above 6 m/s, on the held-out matches (log-loss gain +0.044 [+0.021, +0.070])
- So the cross goes to the runner, marked or not: marking doesn't stop the cross, it decides who wins the ball
- Disclosure (one sentence): H1 passed its held-out test; the second hypothesis did not; how we labelled that
- Wording: "finds", not "picks" (SkillCorner's `targeted` is a model label)

## 4. It's a race, and you can see it a second before (160), Figure 1 right
- As the ball goes wide, the whole defence runs back: 8 of 10 outfield defenders (median cross)
- A second before the cross: 1,009 runners; 46% marked, 41% nobody near, 13% a defender near but on the wrong side; two crosses in three (328 of 482) have an unmarked runner
- When the cross finds him: unmarked wins the ball 40% vs 17% marked (+0.24 [+0.18, +0.29])
- Reached in time by the cross: 24%; still free: 46% (+0.23 [+0.04, +0.38]). Getting there late still works
- Being near is not enough: wrong side 36%, nobody near 42%
- 5 of the 9 goals by picked-out runners came from runners unmarked a second before and still free at the cross (first to cut if over budget)
- (Counter-attack check moved to section 7)

## 5. First look with body pose (70)
- SkillCorner body pose (head direction) for the 2 matches that have it: 52 runners unmarked a second before
- Defenders watch the ball: head on the ball about three-quarters of the 2 s before
- Half of them (27 of 52) were behind the best-placed defender's head a second before (not "he could not see them": head is not gaze)
- 10 of 52 were in the middle of his view, within his reach, and still not picked up: he saw him and didn't go
- Two problems, two fixes: scanning for the first, the decision for the second. Two matches: a first look, not evidence
- Say "unmarked", not "free": 7 of the 10 had a defender near but on the wrong side

## 6. The tool (120), Figure 2
- For every runner unmarked a second before: which defender could get goal-side within 4 m of where he's heading with the smallest change of course
- "Could reach" = a change defenders actually made in 95% of the last seconds before these crosses (2.2 m)
- 68% within reach (median change 0.5 m); 32% already out of reach: that race was lost when the ball went wide
- Figure 2: Moreno, Auckland vs Macarthur 54:53, against a low block; Adamson needed 1.9 m; nobody went; Moreno free, first touch, shot (xG 0.32). Example chosen to illustrate
- Output: a review list, one row per unmarked runner (547), ready to clip for players

## 7. How far to trust it (90)
- Step 1 passed a held-out test; everything after is exploratory (all 20 matches; pose 2)
- The 4 m line was chosen after seeing data, the 7 m zone before; holds at 3-5 m, 0.7-1.5 s before, well-tracked players only, and against a settled block (42% vs 18%): not a counter-attack effect
- Not causal: a runner left free may be one the defence chose to leave; only the last second, not the earlier cat-and-mouse (decoy runs, markers dragged away)
- 20 matches: associations, no team rankings; SkillCorner labels are model outputs; about 43% of positions extrapolated

## 8. For coaches, and open source (80)
- Three instructions (your wording): start the race when the ball goes wide; win the space in front of him, near is not enough; the runner is the danger, not the man standing still
- The review list per match; the functions need only tracking and cross frames
- Next: body pose on more matches, corners and set pieces
- Credit: Shah 2026 and `Arnoldek11/read-and-position` (reachable positions); `Jalzn/when-is-a-cross-decided` (package)

## 9. Reproduce (100)
- Clone, `python3.12 -m venv .venv`, `pip install -r requirements.txt`, `python run_all.py`
- Downloads the SkillCorner data (about 2 GB) and the body pose for 2 matches (about 1.2 GB, step 19), runs the 15 numbered steps and the tests; about 5 minutes after installing without pose (fresh clone, 16 Dec); re-time with pose on Friday
- Outputs: logs in `data/processed/logs/`, tables in `data/processed/`, the two figures in `figures/`
- The held-out test (step 07) runs once; Python 3.12, pinned versions, no proprietary software
