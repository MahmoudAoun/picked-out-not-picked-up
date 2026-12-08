# Web methods survey: defensive behaviour from tracking data (2015-2026)

Date of survey: 2026-10-17. Method: WebSearch to find candidates, WebFetch to open each page. Only items whose page I actually opened are in the main list. Where a page opened but showed only a title (no abstract), it is marked ABSTRACT-NOT-SEEN. Several PDFs returned binary (not readable) and are listed under "Not opened". Fetch tool summaries were produced by a small model, so numbers should be re-checked against the paper before quoting in the README.

Feasibility legend (our data = x,y at 10 Hz, ~43% extrapolated, ~25% empty frames, plus SkillCorner dynamic events / phases / EPV):
- FEASIBLE = needs only x,y (+ events we have)
- PARTIAL = feasible with simplifications, or needs care with missing frames
- NOT FEASIBLE = needs body pose, labelled data, large external training sets, or a different data type

---
## Theme 1: Pressing / pressure quantification

### 1.1 Real Time Quantification of Dangerousity in Football Using Spatiotemporal Tracking Data
- Authors: Link, Lang, Seidenschwarz. 2016. PLoS ONE 11(12): e0168768. DOI 10.1371/journal.pone.0168768. https://pmc.ncbi.nlm.nih.gov/articles/PMC5201291
- Claim: per-moment danger of the ball carrier = Zone x f(Control, Pressure, Density); Dominance correlates r=.82 with betting-odds win probability.
- Method: hand-built geometric model. Pressure = sum over defenders in angle-dependent zones of (1 - d/r(alpha)), squashed 1-exp(-k x). Density = defenders blocking shot/pass lanes.
- Data: TRACAB Bundesliga, 64 matches, ball-action detection, goal geometry.
- Limits: constants set by expert judgement, no body orientation, expert agreement only fair (kappa .32).
- Relevance: classic rule-based pressure and lane-blocking template. FEASIBLE (positions + ball carrier from events; ball x,y if present). Good as an interpretable baseline.

### 1.2 Visual Analysis of Pressure in Football
- Authors: Andrienko, Andrienko, Budziak, Dykes, Fuchs, von Landesberger, Weber. 2017. Data Mining and Knowledge Discovery 31(6):1793-1839. DOI 10.1007/s10618-017-0513-2. https://openaccess.city.ac.uk/id/eprint/17464/
- Claim: pressure = defenders acting on ball and opponents; team pressing = aggregate of instances; "time mask" selects disjoint intervals by condition (possession, ball-goal distance, player density).
- Method: computed per-frame pressure + visual analytics. Formula NOT visible on the page I opened (abstract only).
- Data: Bundesliga tracking (provider/Hz not stated on page).
- Limits: abstract admits tactical concepts "not strictly defined"; examples, not validated.
- Relevance: the conditional-aggregation idea (select frames by phase/situation, then summarise) maps directly onto SkillCorner phases of play. FEASIBLE.

### 1.3 Pressing Intensity: An Intuitive Measure for Pressing in Soccer
- Author: Joris Bekkers. 2025 (arXiv:2501.04712, v2 Jun 2025). https://arxiv.org/abs/2501.04712
- Claim: frame-level pressing metric from time-to-intercept of each defender to ball carrier/attackers, turned into a probability by a logistic function.
- Method: Spearman-style motion model (velocity, heading, reaction time). Open-source in `unravelsports`.
- Data: positional tracking (dataset not named on abstract page). Validation not described on page.
- Limits: no validation seen; needs velocity (we can derive from smoothed x,y; 43% extrapolated positions make velocity noisy).
- Relevance: strong candidate for a per-frame, per-defender pressure surface that we can compare with SkillCorner's own engagement events. PARTIAL (velocity quality is the issue).

### 1.4 Quantifying defensive pressure on the ball carrier in soccer based on minimum arrival time
- Authors: Narizuka, Sakamoto, Yamamoto, Yamazaki. 2026 (arXiv:2606.09452, rev. Jul 2026). https://arxiv.org/abs/2606.09452
- Claim: pressure = min over opponents of arrival time to the ball carrier; falls during possession, rises after release; stronger pressure at start -> less progression; at end -> more losses.
- Method: physics-based motion model, one interpretable scalar. "Simple baseline", explicitly no extra modelling assumptions.
- Data: all 306 J1 League 2023 matches, synchronized event + tracking.
- Limits: one league/season; confounding not detailed on page.
- Relevance: easiest, most defensible pressure metric; can be validated against our events (possession outcome, EPV change). FEASIBLE.

### 1.5 Evaluation of soccer team defense based on prediction models of ball recovery and being attacked
- Authors: Toda, Teranishi, Kushiro, Fujii. arXiv 2021, PLoS ONE 2022. https://arxiv.org/abs/2103.09627
- Claim: predict frequent events (ball recovery, being attacked) instead of rare goals; the resulting index moderately correlates with season outcome (r=0.397).
- Method: classifiers on tracking + action data. Data: 45 matches.
- Limits: pilot, small data, moderate correlation.
- Relevance: justifies using dense proxy targets (recovery within N s, EPV conceded) instead of goals with only 20 matches. FEASIBLE.

---
## Theme 2: Pitch / space control

### 2.1 Space and Control in Soccer
- Authors: Martens, Dick, Brefeld. 2021. Frontiers in Sports and Active Living 3:676179. DOI 10.3389/fspor.2021.676179. https://pmc.ncbi.nlm.nih.gov/articles/PMC8322620/
- Claim: reviews Voronoi, Taki dominant regions, Fujimura-Sugihara, Fernandez & Bornn (Gaussian influence + learned pitch value); replaces Gaussian influence with data-driven reachability densities (KDE of trajectory endpoints by velocity bin).
- Data: 54 Bundesliga matches, 25 fps. Limits: DFL data unshared, one season, weak correlations (r=0.21 for xA).
- Relevance: our source for the Fernandez & Bornn (Sloan 2018) model description (original not opened, see below). Learning reachability from our own 20 matches is feasible. FEASIBLE.

### 2.2 A Neighbor-based Approach to Pitch Ownership Models in Soccer
- Authors: Mendes-Neves, Meireles, Mendes-Moreira. 2025 (arXiv:2501.05870). https://arxiv.org/html/2501.05870v1
- Claim: KNN (k=1 = Voronoi) with lagged positions, distance decay and smoothing reproduces Voronoi/Spearman/Fernandez controls cheaply with 3 hyperparameters.
- Data: Friends of Tracking "Last-Row" (20 goals). Limits: qualitative validation only; no ball travel time or body blocking.
- Relevance: very fast, so can run on every frame of 20 matches and tolerate noisy positions via smoothing parameter. FEASIBLE.

### 2.3 Interplay between pitch control and top speed in soccer: The stamina factor
- Authors: da Silva, Novillo, Aleta, Lopez del Campo, Resta, Moreno, Buldu. 2025. Scientific Reports 15 (arXiv:2504.18250). https://arxiv.org/abs/2504.18250
- Claim: player-specific top speed (from match data) in pitch control; defenders gain most control "despite not being the fastest"; stamina factor adjusts speed.
- Data/limits: not stated on abstract page.
- Relevance: we can estimate per-player max speed from our 10 Hz data. PARTIAL (extrapolated frames bias speeds).

---
## Theme 3: Team shape, compactness, line height, formation

### 3.1 Prediction-based evaluation of back-four defense with spatial control in soccer
- Authors: Dash, Ide, Umemoto, Amino, Fujii. 2025 (arXiv:2511.06191). https://arxiv.org/html/2511.06191v1
- Claim: relative defensive line height is the strongest correlate of defensive success after turnovers; XGBoost AUC 0.724 (Barca), 0.698 (Real Madrid).
- Method: space score (4 weighted zones), stretch index (hull area + attacker proximity), pressure index (attackers within 3 m), line height; ANOVA + RF/XGB/SVM + SHAP; sequence = 10 events after turnover.
- Data: SkillCorner tracking (25 Hz) + StatsBomb events, 73 matches. Limits: two teams, back-four only, no context; inconsistent counts flagged in the page summary.
- Relevance: closest published analogue to our setting (same vendor, same task, negative transitions). Direct template for compactness features + interpretable model. FEASIBLE.

### 3.2 Statistical analysis of team formation and player roles in football
- Author: Baouan. 2025 (arXiv:2502.03342). https://arxiv.org/html/2502.03342v1
- Claim: Gaussian mixture with hidden permutation matrix assigns players to roles frame by frame; latent regime variable captures formation changes.
- Data: Stats Perform, 100 Ligue 1 games, 25 fps (subsampled 1 in 5). Limits: frames independent, initialization-sensitive, one match in detail.
- Relevance: gives role-aware shape without labels; the 1-in-5 subsampling matches our 10 Hz. PARTIAL (needs full 11 players per frame; use only in-period frames with complete 10 outfield players).

### 3.3 Pressing/phase-conditional shape: see 1.2 (time mask) and 3.1 (sequences)

---
## Theme 4: Marking / assignment

### 4.1 A Machine Learning Framework for Off Ball Defensive Role and Performance Evaluation in Football
- Authors: Groom, Belo, Rice, Anderson, Wang. 2026 (arXiv:2601.00748). https://arxiv.org/html/2601.00748v1
- Claim: label-free covariate-dependent HMM infers man-marking vs zonal assignment over time on corners; yields man-marking attention, evasion, switch rate; Group Coverage Advantage vs Monte Carlo role-conditioned "ghost" positions; GATv2 reception prediction (~48% top-3 vs 23.75% for human analysts).
- Data: Premier League 2020-24, 14,678 corners, 25 fps, proprietary. Limits: tailored to set pieces, no "uninvolved" state, possible future leakage, code not shared.
- Relevance: the marking HMM idea (states = mark attacker i or zone, transitions driven by distance and velocity alignment) is feasible in open play with x,y only, but the emission model must be re-fitted for open play. PARTIAL.

### 4.2 Evaluation of off-the-ball actions in soccer (defensive anticipation)
- Authors: Wu and Swartz (page header lists "Lucas Simon", citation lists Wu). 2023. Statistica Applicata - Italian J. Applied Statistics 35(2). https://www.sa-ijas.org/ojs/index.php/sa-ijas/article/view/199
- Claim: predict a typical defender's velocity from the situation (~4M spatio-temporal instances); metric = actual vs predicted velocity; drops with fatigue.
- Relevance: "expected movement" model needing only x,y; with 20 matches the training set is smaller (about 20 x 90 min x 10 Hz x 10 players still large). PARTIAL.

---
## Theme 5: Defensive decision-making, ghosting, deep learning

### 5.1 A Graph Neural Network deep-dive into successful counterattacks
- Authors: Bekkers, Sahasrabudhe. 2024 (arXiv:2411.17450; first accepted MIT Sloan 2023). https://arxiv.org/abs/2411.17450
- Claim: GNN on tracking graphs predicts counterattack success; defenders' node features matter more than attackers'.
- Data: 20,863 frames, 632 games (MLS, NWSL, internationals), broadcast tracking + on-ball events. Limits: broadcast tracking noise, graph package released (open source).
- Relevance: demonstrates a GNN can run on broadcast-derived (noisy) tracking, same quality class as ours. PARTIAL (20 matches is little for deep nets; use small GNN or frozen features).

### 5.2 Data-Driven Ghosting using Deep Imitation Learning
- Authors: Le, Carr, Yue, Lucey. MIT Sloan 2017. https://www.sloansportsconference.com/research-papers/data-driven-ghosting-using-deep-imitation-learning
- ABSTRACT-NOT-SEEN on the page. Third-party search snippet (not opened separately): imitation learning on a season of soccer tracking to generate a league-average defensive "ghost" to compare with actual team movement. UNVERIFIED beyond that.
- Relevance: origin of ghosting. NOT FEASIBLE at scale with 20 matches; a lightweight version (role-conditioned regression of defender position on ball + team centroid) is PARTIAL.

### 5.3 Making Offensive Play Predictable - Using a Graph Convolutional Network to Understand Defensive Performance in Soccer
- Authors: Stoeckl, Seidl, Marley, Power. MIT Sloan 2021. https://www.sloansportsconference.com/research-papers/making-offensive-play-predictable-using-a-graph-convolutional-network-to-understand-defensive-performance-in-soccer
- ABSTRACT-NOT-SEEN. Only the title and author list confirmed from the page. Content of the method (xReceiver / xThreat / xPass, "Defensive Impact") comes from a search snippet about a Stats Perform page and is UNVERIFIED.
- Relevance: idea = defense value measured by how it changes attacker options. Needs large training data. NOT FEASIBLE as-is; PARTIAL via simple pass-lane blocking counts.

### 5.4 The Pressing Game: Optimal Defensive Disruption in Soccer
- Authors: Bojinov, Bornn. MIT Sloan (page lists SSAC26; year not stated on page). https://www.sloansportsconference.com/research-papers/the-pressing-game-optimal-defensive-disruption-in-soccer
- Claim (abstract only): learns a spatial map of each team's defensive strengths/weaknesses from pass disruption; byproduct is a team offensive control surface; distinguishes high press vs sit back. Method details not on page. Data not stated.
- Relevance: team-level spatial defensive maps are a good presentation format. PARTIAL (we have only 20 matches, so heavy shrinkage / spatial smoothing is needed).

### 5.5 Wide Open Gazes: Quantifying Visual Exploratory Behavior in Soccer with Pose Enhanced Positional Data
- Author: Bekkers. 2026 (arXiv:2602.18519). https://arxiv.org/abs/2602.18519
- Uses head/shoulder pose + pitch control; 32 Copa America 2024 matches. NOT FEASIBLE (needs pose). Listed only to show what we cannot do.

---
## Theme 6: Missing / noisy / extrapolated tracking

### 6.1 Training-Free Off-Screen Player Imputation for Broadcast-Based Spatial Football Analytics
- Author: Choi. 2026 (arXiv:2607.11548). https://arxiv.org/abs/2607.11548
- Claim: ignoring hidden players gives 25.1-26.9 pp hidden-zone pitch-control error; role-anchored centroid voting halves it (12.2-13.8 pp). Median position error 3.3-8.9 m for occlusions <=9.6 s; most hidden observations are longer than that.
- Data: Metrica open tracking (3 matches), simulated viewports, 2 broadcast windows. Limits as stated on page: simulated, one provider.
- Relevance: directly relevant to our "25% empty frames" and 43% extrapolated: quantifies how much space-control metrics break and gives an evaluation protocol (mask a viewport in a full-tracking clip, measure metric error). The page does not say whether the benchmark's full-tracking source is complete for 22 players. FEASIBLE (benchmark idea); imputation method PARTIAL.

### 6.2 Inferring Player Location in Sports Matches: Multi-Agent Spatial Imputation from Limited Observations
- Authors: Everett, Beal, Matthews, Early, Norman, Ramchurn. AAMAS 2023 (arXiv:2302.06569). https://arxiv.org/abs/2302.06569
- Claim: LSTM+GNN imputes all players from sparse event data (~95% missing), ~6.9 m mean error, -62% vs best baseline.
- Relevance: error scale (~7 m) is a useful reference for what is "good" imputation. NOT FEASIBLE to replicate (training data); useful as error benchmark.

### 6.3 Football analytics based on player tracking data using interpolation techniques for the prediction of missing coordinates
- Authors: Kontos, Karlis. 2023. Statistica Applicata 35(2). DOI 10.26398/IJAS.0035-010. https://sa-ijas.org/ojs/index.php/sa-ijas/article/view/202
- Compares interpolation methods for broadcast-censored tracking; methods not named on the page I opened.
- Relevance: supports a simple interpolation + masking policy. FEASIBLE.

### 6.4 Continuous football player tracking from discrete broadcast data
- Authors: Penn, Donnelly, Bhatt. 2023 (arXiv:2311.14642). https://arxiv.org/abs/2311.14642
- Estimates continuous full-pitch tracking from discrete broadcast-derived data. Technical details not on the abstract page. PARTIAL (idea: model uncertainty), UNVERIFIED on method.

### 6.5 Velocity Completion Task and Method for Event-based Player Positional Data in Soccer
- Authors: Umemoto, Fujii. 2025 (arXiv:2505.16199). https://arxiv.org/abs/2505.16199
- Completes velocities from event-snapshot positions; shows downstream methods can run on the completed velocity. Relevance: velocity is the weak point of extrapolated tracking; indicates velocity is the field's recognised gap. NOT FEASIBLE to replicate; context only.

---
## Not opened (do NOT cite as verified)
- Spearman et al. 2017, "Beyond Expected Goals" and Spearman 2017 pass-probability (Sloan): only seen in search snippets and secondary papers. Researchgate fetch returned 403.
- Fernandez & Bornn 2018, "Wide Open Spaces" (Sloan): only via 2.1 (opened) and 2.2.
- Bauer & Anzer 2021, "Data-driven detection of counterpressing", DMKD 35(5):2009-2049, DOI 10.1007/s10618-021-00763-7: Springer redirected; snippet says XGBoost, 134 features, >20k labelled situations, 97 matches, AUC 87.4%. UNVERIFIED.
- Herold et al. (pressing, machine learning in football): not found/opened. UNVERIFIED.
- Kim et al. 2022 SoccerCPD (formation/role change-point): DeepAI link returned a homepage. UNVERIFIED.
- Guan, Cao, Swartz "Parking the bus" (convex hull as defensive style): PDF returned binary. UNVERIFIED.
- Casciolio and Wang 2025 cover shadows (Hudl): 403. StatsBomb 360 docs and blog posts: seen only as search results. CMU SURE 2025 poster on pressing with SkillCorner open data (MLS): binary PDF.
- Two arXiv IDs I guessed from memory returned unrelated papers and were discarded.
- Toda, Teranishi et al and Teranishi "creating scoring opportunities via trajectory prediction" (MLSA@PKDD/ECML 2022): the second was only a DBLP snippet. UNVERIFIED.

---
## Feasibility summary
Feasible with x,y at 10 Hz + events: Link-style pressure/density (1.1); min-arrival-time pressure (1.4); pressing intensity (1.3, with velocity smoothing); KNN/Voronoi/Spearman-like control (2.1, 2.2); hull/stretch/line height/space score features (3.1); conditional frame selection by phase (1.2); proxy-target evaluation (1.5); interpolation and masking benchmark (6.1, 6.3).
Partial: formation/role GMM (3.2); marking HMM (4.1); expected-velocity anticipation (4.2); small GNN (5.1); team defensive maps (5.4); per-player top speed (2.3).
Not feasible: pose/gaze (5.5); full-scale ghosting and Stats Perform-scale GCN (5.2, 5.3); learned event-based imputation (6.2, 6.5); anything needing external labels or other data.

## Five most promising method ideas
1. Defensive-line / compactness feature set after turnovers (Dash et al. 3.1 recipe on our events), with an uncertainty-aware version: compute every metric only on frames where all relevant players are observed (not extrapolated) and show sensitivity.
2. Min-arrival-time pressure surface (1.4 + 1.3) per defender, validated against SkillCorner engagement events and EPV: how well does tracking-based pressure explain which engagements are "real"?
3. Missing-data robustness benchmark (6.1 protocol): mask observed frames in our data, recompute pitch control / pressure / line height, report metric error versus fraction extrapolated. Doubles as a methods contribution.
4. Open-play marking HMM (4.1 adapted): label-free man vs zone assignment per defender-phase, then correlate with pressing/engagement outcomes.
5. Role-conditioned "light ghost" for defensive positioning: predict a defender's expected position from ball, team centroid and role (3.2 roles + 5.2 idea), score deviation (4.2 style) as defensive-positioning error, aggregated per team and phase.

## Three gaps
1. No source I opened gives a calibrated uncertainty estimate for pressure/control computed on extrapolated (not imputed-from-video) positions; 6.1 is the nearest and covers off-screen occlusion, not extrapolation of the type flagged in our data.
2. Marking/assignment work (4.1) is only for set pieces and uses proprietary data; open-play man vs zone assignment from 10 Hz noisy data is untested in what I found.
3. Few defensive studies combine tracking-derived metrics with vendor events/phases (only 3.1 uses SkillCorner at all), and I found no validation of tracking pressure against a vendor "engagement" annotation.
