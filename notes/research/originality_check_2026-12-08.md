# Originality check (2026-12-08)

Plan checked: "Holding the line": the 4- or 5-player last line in a low block, its shape, what predicts it being broken, a reachable counterfactual fix, and pose case studies.

Method: GitHub API search (repos pushed after 2026-08-01, plus all 41 forks of the 2026 template `PySport/analytics_cup_research`); READMEs fetched raw and read (third-party text, treated as data); arXiv API (authors Van Haaren, Davis; "Club Brugge", "Arsenal", "Como"); KU Leuven DTAI publication list; Hudl Performance Insights 2025 research stage; local `../papers` (all already covered in `local_root.md`, `local_jesse_davis.md`, `local_extra_finished.md`; nothing new on lines, low blocks or crosses). Limits: GitHub search was rate-limited after ~12 queries; private repos and late entries are invisible; competitor READMEs are works in progress.

## Verdict
**Low originality for "Holding the line".** Every component already exists in at least one public 2027 entry, several polished (tests, packages, videos):

| Our component | Already done by | What they did |
|---|---|---|
| Last line in low block, trust in broadcast tracking | `nowayfootball/backline` | Per-block trust check of defensive metrics; "only the low block" is their headline (same as our gate 1); scene cards for 113 last-line breaks. Author is the Choi arXiv 2607.11548 author. |
| Line height cost/benefit | `Julie-Landrevie/highline` | Higher line vs shots for/against by carrier pressure, position-error simulation, decision tool, pose exploratory. |
| Reachable counterfactual "fix" | `Arnoldek11/read-and-position` | Positioning Value Lost: expected threat at actual vs best reachable position per defender, all 20 matches, leave-one-match-out, pose head-yaw field of view (unseen vs misplaced). |
| Prescriptive re-simulation + pose posture | `kakaz1n/Analyticscup20` ("Defensive Body Language") | Re-simulates the defence (back four kept as a line), 11 error types linked to shots, pose: square at a run start beaten in behind 42% vs 26% open; drills per team. 2 pose matches. |
| Counterfactual defender contribution | `LinLyra/skillcorner-football-defensive-access` | Leave-one-defender-out access; honest null result vs strong baselines. |
| Space left vs average defence | `Peppone248/analytics_cup_2.0_drs` | DRF index vs model of an average defence. |
| After a line break | `ek-projects/defensive-re-expansion-debt` | Width recovery after second-last-line breaks. |
| Line synchrony | 2026 entry `mateusz-gob1/analytics_cup_research` | Group Synchronization Index (Kuramoto-style) incl. defensive line; descriptive, no outcome. |
| Back four after a loss | Dash et al. 2025 (arXiv 2511.06191) | Line height and space control vs box entry/shot. |

Other 2027 entries seen (less overlap): `itzmore-mph/blindside` (pose, blind-side pressing), `luukasaeg/open-before-it-arrives` (pose, receiver orientation), `Arnoldek11/sightline`, `akarayaz/collective-press`, `sroy0211` PC-PLS lanes, `Yuvraj2006py/soccer-lane-tax`, `lukaspobisml` DLOI-Pose lanes, `permyakov-andrew/analytics_cup2026` (collective response after loss, counter-press waves), `ahmadelbabaa/analytics-cup-2` (marking responsibility, WIP), `Bzdikiana/defense-first-spatial-model`, `JeremyBetz/moving-the-defense`, `gokcnkahramn` (pose fatigue), `robertsoliva` (pose movement signature), `DaniLopez23` (pose scanning), `RidhimaGupta4/offball-space`, `GurramVardhanReddy` press resistance, `Danielbala-code` press-bait, `ElliottTDon` EDA, `Vsridhar07` (structures vs styles, no README).

## Named groups
- **KU Leuven / Club Brugge (Van Haaren):** Schepers, Robberechts, Van Haaren, Davis (MLSA 2025, arXiv 2506.22503): pose features (attacker balance, attacker-defender orientation alignment) improve dribble-success prediction; 1,736 UCL 2022/23 dribbles. Cascioli, Wang et al. (Hudl 2025) cover shadows with RBFA: PDF returned 403, **UNVERIFIED** content. MaxSimTag (MLSA 2026) phase retrieval. Rahimian, Davis, Toka (MLJ 2026) pass reception vs defensive structures (local copy, already noted).
- **Arsenal:** no Arsenal-authored paper found (arXiv, DTAI list, Hudl research stage). Arsenal appears only as a team in Umemoto & Fujii's StatsBomb 360 data.
- **Como 1907:** no paper found; their Group CTO spoke on the Hudl/StatsBomb 2025 stage (not research). If Mahmoud has specific papers in mind, ask for titles.
- **Other new:** Umemoto et al. 2026 (arXiv 2610.38308): pose rarely improves action values (3 of 50 comparisons), helps short-horizon action prediction. Song, Torricelli, Klein 2026 (arXiv 2611.39934): structural pressure networks over 1.2 M presses, counterfactual one-player moves.

## Gap found: defending crosses (runners into the box)
- No 2026/2027 entry seen on it. Literature found is notational/video (Mitrotasios et al. 2022, 949 World Cup crosses, 2.1% goals) or attacking-side (Swartz crossing paper, not opened), or corners (Shaw corner-kick marking, Groom et al. 2026 HMM; not open play). A 2025 video-coding study of defender attention against crosses (efsupit.ro) was reported by search but the link resolves to another issue: **UNVERIFIED**.
- Our data: SkillCorner tags 936 `cross_receiver` off-ball runs (20 matches); 32% targeted, 13% received, 28.5% lead to a shot, 5.2% to a goal; 73% vs a low block. Runner and his two nearest defenders detected 96-97% at run end. 90 runs in the two pose matches.
- Overlap risk: `ahmadelbabaa` (marking responsibility in open play) and `kakaz1n` ("too loose on his man", "ball-watching") touch marking; neither is cross-specific as far as the READMEs show.

## How other entries handle xG (checked 2026-12-08)
The data has no xG. Entries that need shot quality fit their own on the 20 matches:
- `Bzdikiana/defense-first-spatial-model` (`dsv/xg.py`, `reports/w3_xg.md`): ridge logistic regression on 524 non-penalty shots (60 goals). Features from tracking at the shot frame: distance, log distance, goal angle (and square), header (and distance x header), opponents in the shooter-posts triangle, GK distance from the shot line and from goal centre, nearest-opponent distance, opponents within 3 m. Held out by match: full model AUC 0.723, log loss 0.328; geometry only AUC 0.692; constant log loss 0.359; total xG 60.0 for 60 goals. AUC 0.754 when no nearby opponent is extrapolated vs 0.690 when some are. Penalties fixed at 0.76, detected as shots from the spot at the start of a short possession.
- `Arnoldek11/read-and-position` (`src/readpos/threat.py`): small logistic xG on distance/10, goal angle and defenders blocking the goal mouth (triangle), fitted on the 20 matches; README reports AUC 0.74.
- No xG: `highline` (shot within 15 s), `Defensive Body Language` (own danger function, compared with ball location), `Peppone248` DRF (SkillCorner EPV); 2026 entry `Eshah7` trained an XGBoost "shot within 10 s" model. `juanksRuiz/shot-dna` has an empty README.
We write our own model (no code reuse from competitors); these results set the expected range for G4.
