# Research log

One entry per paper/method actually opened. Never log a source you haven't read.

## Template
### <Title> (<Authors>, <Year>)
- **Link/DOI:**
- **Claim:**
- **Method:**
- **Data needed:**
- **Limitations:**
- **Relevance to us:** (idea to reuse / gap it leaves / how we differ)

## Themes to cover
- [ ] Pressing / pressure quantification
- [ ] Space control (Voronoi, pitch control)
- [ ] Team shape, compactness, defensive line
- [ ] Marking / defensive assignment
- [ ] Defensive decision-making, value of defensive actions
- [ ] Prior Analytics Cup entries (originality check)

## Detailed notes (by agents, 2026-10-17/18)
Each file lists sources with URL/DOI; anything not opened is labelled UNVERIFIED. Agent summaries came from WebFetch or PDF text extraction, so **re-check numbers before quoting them in the README**.
- `research/local_jesse_davis.md`: Davis folder PDFs (VAEP, pressing value, Markov framework, TGN pass reception, CDF).
- `research/local_root.md`: top-level PDFs (Umemoto & Fujii counterfactuals, Everett et al. spatial teamwork, formation survey, ...).
- `research/local_extra_finished.md`: Bekkers & Sahasrabudhe counterattack GNN, TacticAI, Voronoi.
- `research/web_authors.md`: Davis, Van Haaren, Rahimian, Toka and related groups.
- `research/web_methods.md`: methods by theme (pressing, pitch control, shape, marking, counterfactuals, missing data).
- `research/web_prior_art.md`: prior Analytics Cup entries and open-source packages.
- `research/shah_deep_dive.md`: the 2026 winner in detail.
- `research/states_of_play_rest_defence.md`: definitions of phases, rest defence, possession loss and counter-attack.

## Entries (verified directly)
### The Success Factors of Rest Defense in Soccer (Forcher, Forcher, Altmann, Jekauc, Kempe, 2023)
- **Link/DOI:** https://doi.org/10.52082/jssm.2023.707 (JSSM 22:707-725)
- **Claim:** Quick regain is the main success factor; deeper, more compact rest defence with numerical superiority helps.
- **Method:** Expert interviews + tracking; AdaBoost on 2,500 losses; AUC 0.60, F1 0.64.
- **Data needed:** 153 Bundesliga matches, TRACAB 25 Hz, DFL events.
- **Limitations:** 3% positive class; top predictors are post-loss; only one group tactic; Voronoi ignores velocity.
- **Relevance to us:** The baseline to beat, and evidence that at-loss structure alone predicts weakly.

### Prediction-based evaluation of back-four defense with spatial control in soccer (Dash, Ide, Umemoto, Amino, Fujii, 2025)
- **Link/DOI:** https://arxiv.org/abs/2511.06191
- **Claim:** Relative line height and space score are the strongest predictors of defensive success after a loss.
- **Method:** Features over 10 events after a loss; ANOVA; XGBoost AUC 0.72 / 0.70; per-sample 80/20 split + 5-fold CV (not grouped by match).
- **Data needed:** SkillCorner tracking 25 Hz + StatsBomb events, 73 LaLiga 2023-24 matches.
- **Limitations:** Two teams only; possible match leakage; failure = box entry, shot or goal.
- **Relevance to us:** Closest prior work, from the same lab as the counterfactual paper. Our differences must be explicit.

## Entries

### The New Benchmark for XY Tracking (SkillCorner, 17 Nov 2026; vendor article, not peer reviewed)
- **Link/DOI:** https://landing.skillcorner.com/us/articles/the-new-benchmark-for-xy-tracking
- **Claim:** V4 tracking improves on V3 (2024) on every measure, including a "full rework" of the extrapolation model for off-screen players, and adds frame-level error predictions.
- **Method:** Validation against optical ground-truth tracking, 1,375 matches (leagues and provider not named). Extrapolation model uses "Computer Vision tracking outputs on visible objects (ball, player, main referee) to predict likely movements by bridging the non-visible frame gaps".
- **Data needed:** n/a.
- **Limitations:** Self-reported; averages only (no error vs time off-screen); ground truth unnamed. Numbers read via WebFetch summaries (two fetches agreed).
- **Relevance to us:** The only quantitative source on off-screen error (V3 position MAE 3.40 m vs 1.03 m visible; speed accuracy 65.6% vs 74.3%). Our own checks agree on the mechanism (gaps bridged at both ends, smoothed). Supporting product page (https://skillcorner.com/products/football/xy-tracking-data) says only "temporal and graph-based networks".

### kloppy issue #639: keep the is_detected flag for SkillCorner (amin8448, Oct 2026)
- **Link:** https://github.com/PySport/kloppy/issues/639 (linked PR #668, in review as of 6 Dec 2026)
- **Claim:** kloppy drops `is_detected`, so users cannot separate observed from estimated positions; 40.7% of player records extrapolated in match 1886347.
- **Relevance to us:** Shows the open-source community is only now starting to expose detection status, which supports open-source potential for any detection-aware tooling.

### What Makes a Dribble Successful? Insights From 3D Pose Tracking Data (Schepers, Robberechts, Van Haaren, Davis, 2025)
- **Link/DOI:** https://arxiv.org/abs/2506.22503 (MLSA 2025 per DTAI list). Abstract page opened only.
- **Claim:** Pose features (attacker balance, attacker-defender orientation alignment) add to 2D features for predicting dribble success.
- **Method:** ML on pose features, 1,736 dribbles, UCL 2022/23 (provider not stated on the page).
- **Relevance to us:** KU Leuven + Club Brugge precedent for pose in 1v1 defending contexts; orientation alignment is a reusable feature idea.

### Does 3D Pose Improve Action Valuation in Football? (Umemoto, Ide, Majumder, Brefeld, Fujii, 2026)
- **Link/DOI:** https://arxiv.org/abs/2610.38308 (abstract page opened).
- **Claim:** Pose improves action values in only 3 of 50 comparisons (torso/head orientation); helps predicting the next action 0.2 s ahead and pass success.
- **Relevance to us:** Sets expectations: pose is most useful for short-horizon, orientation-driven questions, not as a general value booster.

### Structural pressure networks and the collective resolution of high-pressing sequences (Song, Torricelli, Klein, 2026)
- **Link/DOI:** https://arxiv.org/abs/2611.39934 (abstract page opened).
- **Claim:** Graph features at press onset predict press success; team expected press value correlates with xG difference in 29 league-seasons; counterfactual one-player moves.
- **Relevance to us:** Pressing is saturated (also several 2027 entries); avoid.

### Analysis of Crossing Opportunities at the 2018 FIFA World Cup (Mitrotasios, Kubayi, Armatas, Larkin, 2022)
- **Link/DOI:** doi:10.26773/mjssm.220305 (PDF opened, first pages read).
- **Claim:** 949 open-play crosses, 20 goals (2.1%); descriptive and chi-square analysis of cross mechanism and match status.
- **Method:** Notational video analysis.
- **Relevance to us:** Crossing research is mostly notational and attacking-side; tracking-based cross defending looks open.

### When Is a Cross Predictable? Uncovering Temporal Leakage in Soccer Tracking Data (authors not named in the package README, SSAC27, 2026)
- **Link/DOI:** https://github.com/Jalzn/when-is-a-cross-decided (replication package README opened 2026-12-15; **the paper itself not opened**: cite the package, not the paper's claims).
- **Claim (as the README states it):** cross success becomes more predictable after the strike, and part of the apparent gain is leakage from reconstructed post-strike ball tracks; defensive movement in the first 0.6 s after the strike carries most of the clean gain; a pre-strike score replicates across four leagues.
- **Method:** 10,871 crosses (commercial feed), match-grouped logistic and tabular models over a time grid around the strike; ball-feed linearity audit on four feeds incl. SkillCorner open data.
- **Data needed:** commercial tracking (only anonymised summaries shipped).
- **Relevance to us:** tracking research on crosses exists, so no "first" claim. Leakage is the methodological risk to name (extrapolated positions, `targeted`); our detected-only check answers it. Attacking-side predictability, not who to pick up.

Full competitor and literature scan: `research/originality_check_2026-12-08.md`; update `research/originality_check_2026-12-15.md`.
