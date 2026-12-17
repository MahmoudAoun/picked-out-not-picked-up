# Analytics Cup 2027 — Football: Defensive Positioning

Competition entry (single author: Mahmoud Aoun). Full brief: `claude/brief.md` — read it before proposing scope.
Question space: how tracking + contextual data help us understand how players and teams defend (team shape, spacing, pressure, compactness, marking, decision-making).

**Question: "Who should you pick up?"**, about defending open-play crosses (topic chosen 2026-12-08, framing agreed 2026-12-14, rebuilt without hindsight 2026-12-15). Finding: a cross is defended before the ball arrives. The cross finds the runners arriving at speed (passed its held-out test, H1). A second before the cross you can see who will be free: picked-out runners with no goal-side defender within 4 m then win the ball far more often, unless someone picks them up by the cross (exploratory, step 16). Deliverable: instructions for your own defenders from what they could see in time (every runner needs someone goal-side before the cross; pick him up early; the runner is the danger, not the man standing still) and a review tool that names the best-placed defender for each unmarked runner. Nothing that uses hindsight goes in the entry. Rest defence was dropped: the back line is mostly unobserved after possession losses high up the pitch.

**At the start of every session read** `notes/project_plan.md` (problem, plan, milestones), then `notes/decisions.md` (dated log of every decision and result; newest at the bottom) and `notes/crosses_definitions.md` (pre-registered definitions and tests).

## Pre-registration and held-out matches
- Definitions, thresholds and tests are fixed in `notes/crosses_definitions.md` **before** results are seen. Any later change goes in `decisions.md` with the date and reason. Failed tests are reported as findings (e.g. K1), never quietly dropped.
- The 20 matches were split into 10 discovery and 10 confirmation matches (lists and seed in `decisions.md`). The single confirmation run (`notebooks/07_confirmation.py`) took place on 2026-12-10: H1 confirmed, H2 not. **Never rerun it.** All 20 matches may now be used, but every new result is exploratory and must be labelled so.
- Exploratory results stay labelled as exploratory until confirmed.

## Hard rules (disqualification risks)
- Use ONLY the provided SkillCorner data (and prior Analytics Cups). Never fetch, scrape or suggest external data, video or extra matches.
- Everything must run without proprietary software (no Excel/Tableau/PowerBI).
- Repo must be public, MIT-licensed (`LICENSE.md` exists), and work out of the box from a clean environment.
- Do not commit data. `/data/` is gitignored; `src/data/download_data.py` fetches it.
- **Deadline: Saturday 19 December 2026, 08:00 UTC (09:00 CET).** Work sessions left: Thursday and Friday evenings.
- Submission = YouTube video of **max 3 min** (what we did, why this problem, how we approached and solved it, implications and open-source potential) + public repo + `README.md` of **max 1000 words and max 2 figures/tables total**, in the author's own words, aligned with the video, with enough documentation to reproduce results in a clean environment. Keep every analysis decision traceable to that budget.

## Judging criteria (20% each)
Relevance · Methodology · Originality · Communication · Open-source potential.
Prefer one sharp question, a transparent method, and one very clear visual over many metrics.

## Data
- `data/raw/matches/<id>/`: `*_match.json`, `*_tracking_extrapolated.jsonl`, `*_phases_of_play.csv`, `*_dynamic_events.csv`. 20 A-League 2024/25 matches have tracking, events and phases (all downloaded; ~2 GB). ~25% of in-period frames have no tracking and ~43% of player positions are extrapolated: see `notes/data_schema.md`.
- `data/raw/aggregates/`: season-level A-League 2024/25 physical, OBR and passing CSVs (no defensive tracking).
- `data/raw/matches.json`: match list.
- Schema notes go in `notes/data_schema.md`. Reference tutorials are in `reference_docs/tutorials/`.
- Tracking pitfalls to check every time: attacking direction flips at half-time, team/side IDs, frame rate, extrapolated (not observed) positions, off-screen players. Tracking is in fixed broadcast coordinates, while event coordinates are normalised so the team in possession attacks left to right.
- SkillCorner labels (`cross_receiver` runs, `targeted`, `received`, phases, `defensive_structure`) are model outputs, not ground truth.
- Goals: **66** in the 20 matches (scores in `match.json`); 63 can be located at a shot. `lead_to_goal`/`lead_to_shot` are sequence flags, not counts. See `notes/data_schema.md` ("Goals and goal labels").

## Stack and layout
- Python 3.12, venv at `.venv`. Deps in `requirements.txt` (polars, pandas, numpy, scipy, matplotlib, mplsoccer).
- `src/data` loading and downloading · `src/features` metrics · `src/models` modelling · `src/visualization` plots.
- Notebooks (`notebooks/`) are for exploration only. Final logic lives in `src/` and must be runnable from a single entry point.
- Analysis steps are numbered scripts `notebooks/NN_name.py`, run in order from the repo root: `PYTHONPATH=. .venv/bin/python notebooks/NN_name.py`. Each states what it needs. Outputs go to `data/processed/` (not committed) and figures to `figures/`. Tests: `.venv/bin/python -m pytest`.
- Keep dependencies minimal; add to `requirements.txt` whenever you import something new.

## Conventions
- Match surrounding code style; short docstrings; type hints on public functions.
- Prefer polars for large tracking frames; pandas where mplsoccer needs it.
- Work in small verifiable steps. After computing a metric, plot a sanity check (a single frame, pitch positions, speed distributions) before building on it.
- Add a small test for each feature function in `tests/`.
- Never edit files in `reference_docs/`.

## Research rules
- Log every paper in `notes/research_log.md` (title, authors, year, URL/DOI, claim, method, relevance to us).
- **Never cite a paper you have not opened.** If you cannot verify a source, say so.
- Before committing to an idea, check for prior Analytics Cup entries and published work to assess originality.

## Working agreements
- Use plan mode for anything non-trivial and wait for approval before large changes.
- Ask before pushing, creating remotes, or any outward-facing action. Commit only when asked.
- Write findings and decisions to `notes/` rather than leaving them in chat.
- Report results honestly, including failures and small-sample limitations (20 matches: about 750 cross runners, about 290 picked out, 66 goals; no team rankings).
- Evaluate ideas critically with evidence before endorsing them, and label anything unverified.
- README and video are in Mahmoud's own words: Claude drafts the analysis, structure, numbers and figures; Mahmoud writes the prose.
