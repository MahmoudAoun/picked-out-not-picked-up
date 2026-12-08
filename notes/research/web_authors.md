# Web scan: defensive-positioning literature (KU Leuven DTAI, SciSports, Rahimian/Toka, related)

Scan date 2026-10-17. Method: WebSearch to find, WebFetch to open each source. Every entry below was opened; fields that the opened page did not show are marked "not shown". WebFetch summarises pages with a small model, so treat details as page-level, not full-text-verified. Full PDFs were NOT read unless stated. LinkedIn was not used.

Important honesty note on the named authors: searches surfaced NO 2022-2026 defensive-positioning tracking paper by Decroos, Bransen or Van Haaren. Their public defensive-relevant output is on-ball/event based (VAEP, chemistry, mental pressure) or methodological. The relevant named-author items are listed in section A.

## A. Named authors

### A1. Rahimian & Toka (2023) - A data-driven approach to assist offensive and defensive players in optimal decision making
- Authors: P. Rahimian, L. Toka. Venue: Int. J. Sports Science & Coaching 19(1)/vol 19 issue 1, pp 245-256 (page listed 2023; search snippet said 2024). DOI 10.1177/17479541221149481. URL https://lida.sport-iat.de/dfb/Record/4085464
- Claim: optimal policy suggests defenders in the wings foul / kick out more than clear; in the centre clear more than foul/kick out.
- Method: deep reinforcement learning over interrupted-possession decision points. Data: event + tracking.
- Limits: abstract only opened; defender action set is coarse (clear/foul/out), not positioning.
- Gap: decision-making for defenders is about actions, not where to stand. A positioning counterpart is open.

### A2. Rahimian, Davis & Toka (2026) - Temporal Graph Network Framework for Quantifying Pass Reception Probabilities Against Defensive Structures
- Venue: Machine Learning 115 (2026). DOI 10.1007/S10994-025-06935-6. URL https://mlanthology.org/mlj/2026/rahimian2026mlj-temporal
- Claim: TGNs estimate whether a forward pass from the middle third reaches a given teammate or is intercepted; examines passes that bypass lines, land inside or pass through the defensive structure; reports gains over baselines.
- Data: tracking + events (page says "temporal, spatial, relational data"). Limits: only abstract opened; middle-third forward passes only.
- Relevance: defensive structure seen as an obstacle field. Can be inverted into "which passing lanes does this shape deny" using SkillCorner passing-option / EPV events. Code: none seen.

### A3. Van Roy, Robberechts, Yang, De Raedt, Davis (2026) - Leaving Goals on the Pitch: Evaluating Decision Making in Soccer
- Venue: MIT SSAC26. URL https://www.sloansportsconference.com/research-papers/leaving-goals-on-the-pitch-evaluating-decision-making-in-soccer
- Page showed title and authors only (abstract empty, no year, no data). Content UNVERIFIED. Offensive decision making by title; cited as evidence KU Leuven works on counterfactual decision evaluation.

### A4. Robberechts (2019) - Valuing the art of pressing (VPEP), StatsBomb Conference (older than window but the KU Leuven pressing baseline)
- Opened only via secondary summary: https://thexgfootballclub.substack.com/p/understanding-the-effectiveness-of-pressing-in-different-game-scenarios-quantifying-pressing-bfb132ac697 . Original paper not opened. Blog flags its own possible label mix-up.
- Claim (per blog): value of a press = change in P(win ball back within k actions) and P(concede shot within k actions) vs not pressing, losses weighted C=5; XGBoost + logistic stacking; AUC 0.90 recovery, 0.81 shot.
- Data: StatsBomb event data with pressure events, 5 leagues 2018/19. Limits: event-only, no off-ball geometry.
- Merckx, Robberechts, Euvrard, Davis (MLSA 2021) extended it with tracking pitch-control features: seen ONLY as a citation in Bekkers' paper list; UNVERIFIED, not opened.
- Relevance: SkillCorner already supplies engagement/pressing events, so the VPEP target (regain vs concede within a short horizon) is directly reproducible with tracking features.

### A5. Van Roy, Cascioli, Davis (2024, MLSA23, Springer CCIS 2035, pp 11-23) - ETSY: rule-based event and tracking synchronisation
- Seen only in workshop schedule (https://dtai.cs.kuleuven.be/events/MLSA23/schedule.php) - title/authors confirmed, content UNVERIFIED. Relevance: SkillCorner events are already synced, so low value.

### A6. KU Leuven MLSA26 paper "MaxSimTag: Few-Shot Tactical Phase Retrieval via Self-Supervised Tracking Representations"
- Listed on https://dtai.cs.kuleuven.be/sports/ ; PDF could not be text-extracted; authors and content UNVERIFIED. Possibly relevant for tracking-based phase retrieval.

## B. Defensive metrics and valuation (2022-2026)

### B1. Bischofberger, Ma, Bauer, Arnsmeyer, Baca (2026) - Blame is easier than praise: Measuring off-ball defensive performance in football
- arXiv 2606.19931. https://arxiv.org/abs/2606.19931
- Claim: distributes event-level changes in expected threat to individual defenders by involvement scores from defensive pressure areas; "blame" metric for positioning errors; validity score ~1 SD above best action-based metric.
- Method: role-conditioned baselines within automatically detected team structures; validity via several weak proxies (correlation with external ratings, market values).
- Data: tracking + events; 64 WC men, 116 Frauen-Bundesliga, 336 3. Liga matches. Limits: no ground truth; proxy validation. Code "publicly available" per abstract, URL not shown on page, licence not shown.
- Relevance: closest to our track. Needs: threat per event (SkillCorner EPV), pressure areas, role detection. 20 matches is small for per-player role baselines, so aggregate to team/role-slot.

### B2. Kim, Seo, Choi, Boomstra, Yoon, Park (2025) - Better Prevent than Tackle: Valuing Defense in Soccer Based on GNNs (DEFCON)
- arXiv 2512.10355. https://arxiv.org/abs/2512.10355
- Claim: credits/penalises each defender per attacking situation via change in opponent EPV; correlates with market value. Method: graph attention nets estimate option success/value and defender responsibility. Data: events + tracking, Eredivisie 2023/24 train, 2024/25 eval; plus market value.
- Limits: needs big training data; no code link shown. Relevance: shows credit-assignment framing; with only 20 matches GNN training is risky, but a simplified responsibility model on SkillCorner EPV is feasible.

### B3. Groom, Wang, Belo, Rice, Anderson (2026) - ML Framework for Off Ball Defensive Role and Performance Evaluation
- arXiv 2601.00748. https://arxiv.org/abs/2601.00748
- Claim/method: covariate-dependent HMM infers time-resolved man-marking vs zonal assignments from tracking; role-conditioned ghosts as counterfactual baselines. Scope: corner kicks only. Data provider not named, no code link.
- Relevance: marking detection (man vs zone) is directly a "marking" sub-question. Corners are present in phases of play; small sample per 20 matches.

### B4. Umemoto, Tsutsui, Fujii (2022) - Location analysis ... generalized valuation of defense by estimating probabilities (VDEP)
- arXiv 2212.00021. https://arxiv.org/abs/2212.00021 ; extension 2025 GVDEP at icSPORTS 2025 https://www.scitepress.org/publishedPapers/2025/137069/pdf/index.html
- Claim: team defense value from predicted P(ball gain), P(attacked), scoring, conceding; ball-gain prediction needs only ~3-4 nearest players. GVDEP weights by VAEP. Data: StatsBomb Euro 2020 360 (51 matches, 113k events). Method: XGBoost on nearest-player locations.
- Limits (stated): class imbalance, optimistic CV, driven by "attacked" term, no proactive defense, single tournament. No code.
- Relevance: a minimal-feature (k nearest) model suits our small sample; adds SkillCorner full-pitch tracking where 360 data is a snapshot.

### B5. Dash, Ide, Umemoto, Amino, Fujii (2025) - Prediction-based evaluation of back-four defense with spatial control
- arXiv 2511.06191. https://arxiv.org/abs/2511.06191
- Claim: relative line height (ball minus line depth) most associated with defensive success after possession loss; space control, stretch index, pressure index; XGBoost AUC 0.72/0.70. Data: tracking+events, 2,413 sequences, Barcelona and Real Madrid 2023/24. Limits: two clubs, associational, no code.
- Relevance: directly supports line-height/compactness; SkillCorner has defensive-line events and phases. Replicable across 20 matches/league-wide.

### B6. Gu, Na, Pei, De Silva (2024) - Player Pressure Map
- arXiv 2401.16235. https://arxiv.org/abs/2401.16235
- Pressure representation on possessing team from tracking+events+video (video not available to us). Detail not shown; no code. Relevance: pressure-map visual as a communication device.

### B7. exPress (SSAC26) - Contextual Valuation of Individual Players Within Pressing Situations
- https://sloansportsconference.com/research-papers/contextual-valuation-of-individual-players-within-pressing-situations-in-football . Authors Lee, Joe, Hong, Bauer, Ko (year not shown, SSAC26).
- XGBoost on events + 360 positions -> Expected Pressing Value (xP). Dataset size/validation not shown. Relevance: per-player pressing credit using positions.

## C. Pressure / pressing measures from tracking

### C1. Bekkers (2025) - Pressing Intensity: An Intuitive Measure for Pressing in Soccer
- arXiv 2501.04712 (v1 Dec 2024, v2 Jun 2025). https://arxiv.org/abs/2501.04712
- Time-to-intercept from velocity, direction, reaction time (Spearman-style), logistic to probability. No validation reported on the page. Paper CC BY 4.0.
- Code: unravelsports, https://github.com/unravelsports/unravelsports - MPL-2.0 (file-level copyleft; reusing requires care vs our MIT repo; reimplementing from the paper is safer). Docs https://unravelsports.readthedocs.io/en/latest/api/soccer/models.html : PressingIntensity defaults reaction_time 0.7 s, time_threshold 1.5 s, sigma 0.45; needs velocity data; loads SkillCorner via kloppy. EFPI formation detection also included.
- Relevance: ready-made, but SkillCorner extrapolated positions inflate velocity noise; smoothing and the extrapolation flag must be handled.

### C2. Narizuka, Sakamoto, Yamamoto, Yamazaki (2026) - Quantifying defensive pressure on the ball carrier based on minimum arrival time
- arXiv 2606.09452. https://arxiv.org/abs/2606.09452
- Claim: min opponent arrival time to ball carrier falls through possession; stronger pressure at start -> less ball progression; at end -> higher turnover probability for open-play passes. Data: all 306 J1 2023 matches. No code.

### C3. Yamazaki, Goto, Otoguro, Nishimori, Shiraishi, Narizuka (2026) - A behavioral principle underlying attacker-defender interactions
- arXiv 2607.05845. https://arxiv.org/abs/2607.05845
- Defenders minimise future relative speed to attacker ("relative-speed minimisation"); 1v1 open play, 306 games. v1 preprint, no code. Relevance: a testable behavioural signature of defender decision making from tracking alone.

### C4. Peters, Parmar, Davies, James (2025/26) - Rule-based approach to classify counterpressing, risks and rest defence
- Int. J. Performance Analysis in Sport 26(1):206-222, DOI 10.1080/24748668.2025.2473799. https://repository.mdx.ac.uk/item/219q97
- More players in the rest-defence zone -> fewer shots and less territory conceded; counterpress itself conceded more territory. Data: 380 EPL 2020/21 matches (12,460 sequences). Relevance: rest-defence definition is cheap to compute from tracking + phases of play; SkillCorner has counter-press tags.

## D. Reviews and background

### D1. Forcher, Altmann, Jekauc, Kempe (2022) - Tracking data and defensive play: scoping review
- IJSSC 17(6):1567-1592, DOI 10.1177/17479541221075734. https://lida.sport-iat.de/dfb/Record/4083204
- 23 studies; success linked to high individual pressure, synchronisation, balanced group defending, compact organisation. Useful for framing.

### D2. Forcher, Forcher, Altmann, Jekauc, Kempe (2024) - Is a compact organization important for defensive success?
- IJSSC 19(2):757-768, DOI 10.1177/17479541231172695. https://ucrisportal.univie.ac.at/en/publications/is-a-compact-organization-important-for-defensive-success-in-elit/
- Whole-team compactness barely differs between successful and unsuccessful plays; the 5 defenders nearest the ball are more compact in successful plays. 153 Bundesliga games 2020/21. Key finding: ball-local compactness beats team-wide compactness.

### D3. Mendes-Neves, Meireles, Mendes-Moreira (2025) - Neighbor-based approach to pitch ownership models
- arXiv 2501.05870. https://arxiv.org/abs/2501.05870 . Code github.com/nvsclub/KNNPitchControl (code licence not shown). KNN pitch control that emulates Voronoi/Spearman-style models, fast; useful for a cheap space-control layer on 10 Hz data.

### D4. Industry: SkillCorner, Myers (13 Mar 2025) - Game Intelligence: Out of Possession
- https://skillcorner.com/blog/game-intelligence-out-of-possession
- Defines engagement types (pressure, pressing, recovery press, counter press), jockeying, pressing chains, high/mid/low block from deepest-three-defenders average, and EPV-based effectiveness labels (reduces/stops possession danger, forced backward, line-break prevention, beaten by movement/possession). Model internals not described. Important: our own provider's definitions, so a novel entry should go beyond these labels.

### D5. socceraction (KU Leuven) - https://github.com/ML-KULeuven/socceraction
- MIT; SPADL + VAEP/xT on event data from StatsBomb/Opta/Wyscout/Stats Perform/WhoScored. Not SkillCorner; would need conversion; limited use for tracking-based defense.

## Opened but not usable or not verified
- CMU SURE 2025 "Forced Turnover: Evaluating Pressing Effectiveness in Soccer" https://www.stat.cmu.edu/cmsac/sure/2025/showcase/soccer_tracking/report.html : page body did not load, poster PDF not readable. A search snippet said it used MLS SkillCorner data, pressing = inside oval zone and closing at >1 m/s, effectiveness = turnover within 5 s. UNVERIFIED.
- Jenkins, "Tackling Causality: Frame-Level Defensive Impact with Multi-Agent Transformers" (SSAC26) https://sloansportsconference.com/research-papers/tackling-causality-estimating-frame-level-defensive-impact-with-multi-agent-transformers : page lists "Expected Points Saved" and tackles, sport/dataset not stated (likely American football); treat as UNVERIFIED for soccer.
- Nascimento & Rios-Neto 2023 GABR (arXiv 2307.04215) needs StatsBomb 360; abstract only; no code; skipped.
- SkillCorner Analytics Cup 2026 winner (Amar Shah, simulated annealing positional optimisation, now in DataballPy) was seen only in a search snippet and the 2027 landing page; no defence-focused finalist reported. UNVERIFIED beyond that. Springer MLSA25 TOC (CCIS 2833) was login/redirect blocked.

## Ranked: 5 most useful sources
1. Bischofberger et al. 2026 (B1): off-ball defensive blame via threat-attribution, role baselines, proxy validation protocol; the template for a positioning metric.
2. Dash et al. 2025 + Forcher et al. 2024 (B5, D2): line height and local compactness vs success; simple, replicable with tracking + defensive-line events.
3. Bekkers 2025 / unravelsports (C1): pressing intensity from time-to-intercept; reusable (MPL-2.0), loads SkillCorner via kloppy.
4. Robberechts VPEP (A4) + Umemoto VDEP (B4): outcome-probability framing (regain vs concede) with few nearest players; fits a 20-match budget.
5. Groom et al. 2026 (B3): man vs zonal marking inference with role-conditioned counterfactual ghosts.

## Gaps and ideas
1. Nobody ties defensive shape to SkillCorner's EPV/line-break events: test whether line height and local compactness (nearest 5 to ball) change opponent EPV gain per possession, controlling for phase (high/mid/low block), using SkillCorner's own labels as covariates.
2. Extrapolated-position uncertainty is ignored by every paper above. A robustness analysis (metrics on observed-only frames vs extrapolated, with frame-count weights) would be novel and aligned with the data's quirk.
3. Local (ball-near) vs global compactness gap: Forcher found local matters; a counterfactual "nearest-5 shape vs league-typical shape for the same ball location and phase" (a simple ghost) is untested on tracking from A-League and fits one clear visual.
