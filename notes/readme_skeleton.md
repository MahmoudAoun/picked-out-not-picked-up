# README skeleton (structure and numbers only; the prose is Mahmoud's)

Written 2026-12-16; body pose section added 17 Dec (its 70 words taken from sections 4 and 7). Brief: ≤ 1000 words, ≤ 2 figures or tables in total, own words, aligned with the video, enough documentation to reproduce in a clean environment. Every number is in `readme_numbers.md` with its label ([C] passed the held-out test, [E] exploratory, [T] failed test, [D] count). Suggested word budget per section in brackets; total 1,000.

---

## Title: "Who should you pick up?" (10)
- Subtitle slot: defending open-play crosses with SkillCorner tracking, A-League 2024/25.

## 1. Why this problem (100)
- 482 open-play crosses → 22 of the 66 goals within 10 s (a third). [D]
- Shots after crosses: 0.16 xG per shot vs 0.10 for other shots. [D]
- The question in one line: every coach says "track the runner"; when does it break down, and can you see it coming?

## 2. Data and approach (150)
- 20 matches, tracking at 10 fps, events, phases of play; only the provided data.
- Definitions and tests written before results (`notes/crosses_definitions.md`); 10 matches held back for one final test, run once (10 Dec).
- No hindsight: everything the tool says uses the picture a second before the ball is played.
- Labels used in the README: "passed a held-out test" vs "exploratory".

## 3. The cross finds the runner (120) + Figure 1 (left panel)
- Being free at the cross does not get you picked out: 37.9% vs 37.6% (our first test, failed, reported). [T]
- Speed does: picked-out rate 11% under 2 m/s → 55% at 6+ m/s, on the held-out matches; log-loss gain +0.044 [+0.021, +0.070]. [C]
- Disclosure sentence for "passed" (see `readme_numbers.md`, independent review of 15 Dec).
- Wording: "finds", not "picks" (`targeted` is a SkillCorner model label).

## 4. It is a race, and you can see it a second before (160) + Figure 1 (right panel)
- As the ball goes wide, nearly the whole defence runs back (8 of 10 outfield defenders in the median cross). [D]
- A second before: 1,009 runners; 46% marked, 41% free, 13% wrong side; 328 of 482 crosses have an unmarked runner. [D]
- Picked out: won the ball 40% unmarked vs 17% marked, +0.24 [+0.18, +0.29]. [E]
- Won the race by the cross: 24% (n = 42) vs still free 46% (n = 112), +0.23 [+0.04, +0.38]. [E]
- Near is not enough: wrong side 36% vs nobody near 42%. [E]
- (The counter-attack check moved to section 7, where "settled defences" already was.)

## 5. First look with body pose (70), no figure
- SkillCorner's open body pose (head direction, 25 fps) exists for 2 of the 20 matches: 52 runners unmarked a second before the cross, each with his best-placed defender. [D]
- Defenders watch the ball: the best-placed defender's head pointed within 30° of it for a median 76% of the 2 s before (markers 86%). [E]
- 27 of 52 were behind his head (more than 90°) a second before: a scanning problem. [E]
- 10 of 52 were in the middle of his view (head within 30°), within his reach, and still not picked up by the cross: a decision problem. [E]
- Say it is a first look: 2 matches, 8 of the 10 in one; head direction, not eye gaze.
- Wording: "unmarked", not "free" (7 of the 10 had a defender near but on the wrong side); "behind his head", not "he could not see him" (eyes move; peripheral vision is not modelled).

## 6. The tool (120) + Figure 2 (Moreno card)
- What it does: for every runner unmarked a second before, the defender who needs the smallest change of course to get goal-side within 4 m of where he is heading; reach = what defenders did in 95% of the last seconds (2.2 m).
- Within reach for 68% (median change 0.5 m); 32% out of every defender's reach: lost when the ball went wide. [E]
- Figure 2 facts: Auckland vs Macarthur, 54:53; low block, all 10 defenders running back; Moreno 5.9 m/s, nearest goal-side defender 5.2 m; Adamson 1.9 m change (bigger in 10% of last seconds); still free, first touch, shot xG 0.32, no goal. "Example chosen to illustrate."
- Output: `data/processed/free_runners_review.csv`, one row per unmarked runner (547).

## 7. How far to trust it (90)
- Step 1 passed a held-out test; step 2 and the pose look are exploratory (all 20 matches; pose 2).
- The 4 m line was chosen after seeing data, the 7 m zone before outcomes; holds at 3-5 m, 0.7-1.5 s before, well-observed players only, and against settled defences, so not a counter-attack effect (42% vs 18%). [E, post-hoc]
- Not causal: a runner left free may be one the defence chose to leave; we see only the last second, not the earlier cat-and-mouse (decoy runs, markers dragged away).
- 20 matches: associations, no team rankings; SkillCorner labels are model outputs; about 43% of positions are extrapolated.

## 8. For coaches, and open source (80)
- Instructions (Mahmoud's wording; current drafts): start the race when the ball goes wide; win the space in front of the runner, being near him is not enough; the runner is the danger, not the man standing still.
- The review list per match, ready to clip; functions need only tracking and cross frames. Next: body pose on more matches, corners and set pieces.
- Credit (one sentence each): Shah 2026 and `Arnoldek11/read-and-position` (reachable positions); `Jalzn/when-is-a-cross-decided` (package README, cite the package).

## 9. Reproduce (100; commands can be copied as they are)
```
git clone <repo-url> && cd analytics-cup-2027
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_all.py
```
- `run_all.py` downloads the SkillCorner open data (about 2 GB) with `src/data/download_data.py`, runs the 15 numbered steps in `notebooks/` and the tests, and writes logs to `data/processed/logs/`, tables to `data/processed/` and the two figures to `figures/`. Step 19 also downloads SkillCorner's open body pose for its 2 matches once (about 1.2 GB, `src/data/pose_loading.py`).
- Time: about 5 minutes after installing **without pose** (clean test 16 Dec on a MacBook: download about 1.5 min on a fast connection, steps about 3 min). Re-time with pose in Friday's fresh-clone test.
- Step 07 (the held-out test) runs once; later runs skip it if its output exists.
- Python 3.12; dependencies pinned in `requirements.txt`; no proprietary software.
