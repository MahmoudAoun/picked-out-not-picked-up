# Analytics Cup 2027 — Football: Defensive Positioning

Competition entry (single author: Mahmoud Aoun). Full brief: `claude/brief.md` — read it before proposing scope.
Question space: how tracking + contextual data help us understand how players and teams defend (team shape, spacing, pressure, compactness, marking, decision-making). The specific question is **not chosen yet**; see `notes/decisions.md` once it exists.

## Hard rules (disqualification risks)
- Use ONLY the provided SkillCorner data (and prior Analytics Cups). Never fetch, scrape or suggest external data, video or extra matches.
- Everything must run without proprietary software (no Excel/Tableau/PowerBI).
- Repo must be public, MIT-licensed (`LICENSE.md` exists), and work out of the box from a clean environment.
- Do not commit data. `/data/` is gitignored; `src/data/download_data.py` fetches it.
- **Deadline: 18 December 2026.**
- Submission = YouTube video of **max 3 min** (what we did, why this problem, how we approached and solved it, implications and open-source potential) + public repo + `README.md` of **max 1000 words and max 2 figures/tables total**, in the author's own words, aligned with the video, with enough documentation to reproduce results in a clean environment. Keep every analysis decision traceable to that budget.

## Judging criteria (20% each)
Relevance · Methodology · Originality · Communication · Open-source potential.
Prefer one sharp question, a transparent method, and one very clear visual over many metrics.

## Data
- `data/raw/matches/<id>/`: `*_match.json`, `*_tracking_extrapolated.jsonl`, `*_phases_of_play.csv`, `*_dynamic_events.csv`. 20 A-League 2024/25 matches have tracking, events and phases (all downloaded; ~2 GB). ~25% of in-period frames have no tracking and ~43% of player positions are extrapolated: see `notes/data_schema.md`.
- `data/raw/aggregates/`: season-level A-League 2024/25 physical, OBR and passing CSVs (no defensive tracking).
- `data/raw/matches.json`: match list.
- Schema notes go in `notes/data_schema.md`. Reference tutorials are in `reference_docs/tutorials/`.
- Tracking pitfalls to check every time: attacking direction flips at half-time, team/side IDs, frame rate, extrapolated (not observed) positions, off-screen players.

## Stack and layout
- Python 3.12, venv at `.venv`. Deps in `requirements.txt` (polars, pandas, numpy, scipy, matplotlib, mplsoccer).
- `src/data` loading and downloading · `src/features` metrics · `src/models` modelling · `src/visualization` plots.
- Notebooks (`notebooks/`) are for exploration only. Final logic lives in `src/` and must be runnable from a single entry point.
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
- Report results honestly, including failures and small-sample limitations (one tracked match).
