# Picked Out, Not Picked Up
**Marginal gains in the race to the runner**

Analytics Cup 2027, Football (Europe) · Mahmoud Aoun · SkillCorner tracking, A-League 2024/25 · Video: [YouTube](https://youtu.be/JEt0EhM8fqE) · Slides: [PDF](docs/slides.pdf)

## Why crosses
In 20 A-League matches, 482 open-play crosses were followed within 10 seconds by 120 shots and 22 of the 66 goals, a third. Those shots are better chances (0.16 xG per shot vs 0.10 for other shots). Every coach says track the runner. I asked when that breaks down, and whether a defender could see it coming in time.

## Data and approach
- Only the data provided: SkillCorner tracking, dynamic events and phases of play for 20 matches, and SkillCorner's open body pose for 2 of them.
- Every definition and test was written down before I looked at results (`notes/crosses_definitions.md`). 10 of the 20 matches were held back for one final test, run once on 10 December.
- No hindsight: the tool uses only the picture a second before the ball is crossed. What happened afterwards only checks whether it mattered.
- Each result is labelled **passed a held-out test** or **exploratory** (all 20 matches).

## Step 1: the cross finds the runner
My first test failed: being free at the moment of the cross does not make a runner more likely to be picked out (37.9% vs 37.6%). Speed does. On the held-out matches, runners arriving at under 2 m/s were picked out 11% of the time, runners above 6 m/s 55% (Figure 1, left; log-loss gain +0.044 [+0.021, +0.070]). This **passed a held-out test**; my second hypothesis, that separation at the cross decides who wins the ball, did not.

So the cross goes to the runner whether he is marked or not. The question is whether marking stops him winning the ball.

![Figure 1](figures/fig1_three_steps.png)

## Step 2: a race you can see a second before
As the ball goes wide, nearly the whole defence runs back towards goal (8 of 10 outfield defenders in the median cross). Picking up a runner is a race to the space in front of him.

A second before the cross I found 1,009 runners in or near the box: 46% had a defender goal-side within 4 m, 41% had nobody within 4 m, 13% had a defender close but on the wrong side. Two crosses in three had an unmarked runner.

When the cross found him, an unmarked runner won the ball (first touch) 40% of the time, a marked one 17% (+0.24 [+0.18, +0.29]). If a defender won the race by the time of the cross: 24%; if not: 46% (+0.23 [+0.04, +0.38]; Figure 1, right). Being near is not enough: close but on the wrong side, 36%. **Exploratory.**

## A first look with body pose
In the 2 matches with body pose, 52 runners were unmarked a second before the cross. Their best-placed defender's head pointed at the ball for a median 76% of the two seconds before (markers 86%). Half the runners (27) were behind his head: a scanning problem. Ten were in the middle of his view, within reach, and still not picked up: a decision problem. Two matches and head direction, not eye gaze: a first look, not evidence.

## The tool
For every runner unmarked a second before the cross, the tool names the best-placed defender: the one who needs the smallest change of course to get goal-side within 4 m of where the runner is heading. "Within reach": a change of course of at most 2.2 m in that second, which defenders stayed within 95% of the time. 68% of unmarked runners were within someone's reach (median change 0.5 m). The other 32% were already out of reach: that race was lost when the ball went wide.

![Figure 2](figures/fig2_cross_card.png)

Figure 2 (chosen to illustrate): Moreno runs in unmarked against a low block. Adamson needed a 1.9 m change of course; nobody went; Moreno shot (xG 0.32).

Output: a review for a match, team or player (`python review.py team "Macarthur"`): every unmarked runner (547 in all), the defender named, runner cards and tracking replays, as a web page to show players. Example: [`docs/example_review`](docs/example_review/).

## How far to trust it
- Step 1 passed a held-out test; everything else is exploratory.
- The 4 m line was chosen after seeing data, the 7 m zone before outcomes. Step 2 points the same way at 3-5 m, 0.7-1.5 s before the cross, for well-tracked players only, and against settled defences (42% vs 18%): not a counter-attack effect.
- Not causal: a runner left free may be one the defence chose to leave; I look only at the last second.
- 20 matches: associations, no team rankings. About 43% of positions are extrapolated.

## For coaches, and open source
- Three instructions: start the race when the ball goes wide; win the space in front of the runner, near is not enough; the runner is the danger, not the man standing still.
- The functions need only tracking and cross frames (`src/features/free_runners.py`); installable with `pip install -e .`; tests run on every push. Next: body pose on more matches, corners.
- Related work: reachable positions in Shah (2026) and `Arnoldek11/read-and-position`; tracking research on crosses in `Jalzn/when-is-a-cross-decided`. I found no other public Analytics Cup entry on crosses (GitHub search, 15 December).
- Code written with the help of an AI assistant (Claude Code); the questions, decisions and text are mine.

## Reproduce
```bash
git clone https://github.com/MahmoudAoun/picked-out-not-picked-up.git && cd picked-out-not-picked-up
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_all.py
```
`run_all.py` downloads the SkillCorner open data (about 2 GB) and, once, the body pose of 2 matches (about 1.2 GB), then runs the 15 numbered steps in `notebooks/` and the tests. Outputs go to `data/processed/` and `figures/`; about 6 minutes after installing, downloads included (fresh clone, 17 December). The held-out test (step 07) is skipped once its output exists. Pinned versions, no proprietary software. Definitions and a dated decision log: `notes/`.
