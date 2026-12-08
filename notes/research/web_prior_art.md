# Web prior-art check (originality) - compiled 2026-10-17

Method: WebSearch + WebFetch. WebFetch returns a small-model summary, not raw text, so quotes are as relayed. Only pages that were actually fetched are cited as sources; search-result-only hits are labelled. LinkedIn was only reachable via search snippets (no login); nothing relevant to defending was surfaced there.

## 0. Correction to the premise
There were no 2024 or 2025 PySport/SkillCorner Analytics Cups. The first edition was **Analytics Cup 2026** (A-League 2024/25 data, final in Paris 5 Feb 2026); the current one is "Analytics Cup 2.0" (our 2027 edition). Source: https://skillcorner.com/analytics-cup-2027 and https://landing.skillcorner.com/event-2026/analytics-cup-2026-presentations. "Prior Analytics Cups" data is therefore the same A-League data.

## 1. Prior entries

### 2026 finalists (six; page lists GitHub links, no videos)
| Entry | Track | Defence-related? | What it did / used | Source |
|---|---|---|---|---|
| Amar Shah, "Simulated Annealing For Positional Optimization" (WINNER) | Research | YES, directly | Question: can defensive positioning be optimised in a coach-understandable way. Simulated annealing moves defenders ~0.5 yd steps; objectives = xT-weighted pitch control and mean pressure (DataBallPy pressure model, Herold & Kempe); constraint = ~1 s time-to-intercept; opposition static. Only 10 games. Now merged into DataBallPy. Stated future work: DAS, passing-lane disruption, adversarial/equilibrium positions, coach-in-the-loop objectives, set pieces, PSO. | https://github.com/amarshah1999/analytics_cup_research ; https://amarshah.dev/blog/simulated-annealing-positional-optimization/ |
| Hadi Sotudeh, "Positional Player Scouting" | Research | Indirect | 5x5 occupancy grid per player, templates per SkillCorner position and phase/subphase, kNN w/ Hellinger distance; 71% agreement with SC labels; 267 players. Not framed as defending, but out-of-possession position maps are in it. | https://github.com/hadisotudeh/analytics_cup_research |
| Zach Cochran, "Off Ball Run Decision Making..." | Research | Implicit | Graph/transformer GNN predicting runner trajectory; defenders only as context. | https://github.com/zcochran4275/skill_corner_analytics_cup_tracking_data_research |
| Emaly Vatne, "Worst-Case Scenario Running Demands" | Research | Marginal | Rolling 1-5 min peak demands, preceding events (incl. pressing); ONE match (1925299). | http://github.com/emalyvatne/analytics_cup_research_VatneEmaly |
| Oscar Bartolome Pato, "Dynamic Skills Finder" | Analyst | Not framed | DeltaLake ELT + R Shiny, 130+ aggregated dynamic-event metrics. | https://github.com/Data-Kicks/Dynamic-Skills-Finder |
| Antoine Verdon, "SkPy Analytics Platform" | Analyst | Indirect (regains, line breaks) | SvelteKit replay/dashboard; code-quality caveats admitted. | https://github.com/2nzi/skillcorner-analytics |

### Other public repos touching defence (not finalists; some are 2027 competitors in progress)
- **ElliottTDon/AnalyticsCup2_0**, public, 33 commits: exactly our track (README quotes the brief). PR #1: 15-chart visual defensive EDA: team shape, compactness, pressure, marking/engagements, structure labels, pressing chains, team board, pitch zones, decision flags; 20 matches, phases + dynamic events. No licence stated. Metrics undefined in README. https://github.com/ElliottTDon/AnalyticsCup2_0 and /pull/1. **Direct competitor in "descriptive defensive EDA"; avoid that lane.**
- **DataKnight1/football-match-intelligence** (MIT, Streamlit): pressing height, defensive line shape, field tilt, pitch control, compactness modules, no formulas in README. https://github.com/DataKnight1/football-match-intelligence
- **analytics-2027/analytics** (MIT, Vite/Three.js): 3D/2D replay, body-pose POV, pass analysis w/ nearest opponent and pressure; no defensive module. https://github.com/analytics-2027/analytics
- soccermatics/Soccermatics-Skillcorner: Spearman pitch control + SG-smoothed velocities, no licence file, educational. https://github.com/soccermatics/Soccermatics-Skillcorner
- Search-only (NOT opened): jacksonsbrissa13/melbourne-victory-pitch-control (R, pitch control, video overlay).
- Search-only: Forced Turnover (CMU SURE 2025), https://www.stat.cmu.edu/cmsac/sure/2025/showcase/soccer_tracking/report.html: pressing effectiveness = turnover within 5 s, SkillCorner MLS 2023 (UNVERIFIED, page not opened).

Not yet covered by anyone found: see section 5.

## 2. Open-source packages (what exists, licence)
| Package | Licence | Relevant content | Source |
|---|---|---|---|
| kloppy (PySport) | BSD-3 | Loads SkillCorner tracking (not events); coordinate transforms; no space models | https://github.com/PySport/kloppy |
| floodlight | MIT | SkillCorner open tracking parser (new); centroids, distances/velocities/acc, metabolic power, Voronoi space control, approximate entropy | https://github.com/floodlight-sports/floodlight |
| unravelsports | MPL-2.0 | Pressing Intensity (game/segment), EFPI formation/position identification, graph/GNN, SkillCorner via kloppy | https://github.com/unravelsports/unravelsports |
| databallpy | MIT | Pressure (Herold & Kempe), xT, Voronoi/Gaussian occupation, Defensive Structure Optimization; SkillCorner support not stated on README | https://github.com/Alek050/databallpy |
| socceraction | MIT (unmaintained) | SPADL, xT, VAEP; event data only, on-ball | https://github.com/ML-KULeuven/socceraction |
| mplsoccer | MIT | Pitch plotting, radar, heatmaps; no tracking metrics | https://github.com/andrewRowlinson/mplsoccer |
| SkillCorner/opendata | MIT | 10 matches, tracking 10 fps, dynamic events, phases, aggregates, body pose (2 matches); src has only DynamicEvents/PhasesOfPlay aggregators + plots; tutorials paths 01-04 (custom metrics, animations) | https://github.com/SkillCorner/opendata |
| Friends of Tracking / LaurieOnTracking | not verified | Fetch of the URLs guessed 404; only a search-hit description of a third-party repo. UNVERIFIED. Pitch control (Spearman) is known from the Soccermatics repo above. |
| soccerdata | Apache-2.0 | Scrapers of public sites: irrelevant and off-limits (external data) | https://github.com/probberechts/soccerdata |

Implication: pitch control, Voronoi, pressure (Herold), pressing intensity, formation detection and SA optimisation already exist as libraries. Do not present re-implementation as novelty; reuse and cite, or add a genuinely new layer.

## 3. SkillCorner / PySport posts (public, no login)
- Game Intelligence: Out of Possession https://skillcorner.com/articles/game-intelligence-out-of-possession : OBE types and outcomes (below), block definitions.
- Centre-back defensive behaviour https://skillcorner.com/articles/game-intelligence-applied-analyzing-centre-backs-defensive-behaviour : high-line "stepping forward" (line height >30 m, forward trajectory, half-space/central), "covering space in behind" (backward, >5 m, goal-side start), low-block "protecting penalty area / goal" (xShot >= 0.5); composite z-score 0-100 indexes; Big-5 2025/26 (outside our data).
- Pressing playmakers https://skillcorner.com/articles/contextual-scouting-pressing-playmakers : per-30-min OTIP OBE rates, forced backwards, line-break affected, regain/disruption %, HSR/sprint pressing share. It states no purely positional/tracking-based defensive metric is defined there (space control, line position).
- gi-oop https://skillcorner.com/articles/gi-oop : only names engagement types, no column detail.
- Search-only, not opened: "Introducing our New Pressure Metrics", "Centre-Backs Playing Out From the Back", Smarter Scouting CB/midfielders, 2025 Business Update, and trymso substack on pressing playmakers.
- LinkedIn: search surfaced nothing relevant (one tennis post, unrelated). No login-gated content read.

## 4. What SkillCorner already ships (avoid duplicating)
From published pages plus a column check of a local dynamic_events CSV (pandas, 1 match):
- Event types: `on_ball_engagement` (subtypes pressure, pressing, recovery_press, counter_press, other...), `off_ball_run`, `passing_option`, `player_possession`.
- OBE definitions: pressure = direct pressure on carrier; pressing = pressure within a pressing chain; recovery press = runs backwards to pressure; counter press = within 3 s of turnover. Outcomes: reduces/stops possession danger (EPV-based), forced backward, beaten by movement, beaten by possession, line-break prevention.
- Local columns already present: `pressing_chain`, `pressing_chain_length`, `pressing_chain_end_type`, `index_in_pressing_chain`, `simultaneous_defensive_engagement_same_target(_rank)`, `consecutive_on_ball_engagements`, `last_defensive_line_x_start/end`, `delta_to_last_defensive_line_*`, `last_defensive_line_height_*`, `n_defensive_lines`, `first/second_last/last/furthest_line_break(_type)`, `push_defensive_line`, `break_defensive_line`, `affected_line_break*`, `n_passing_options_line_break`, `angle_of_engagement`, `overall_pressure_*`, `time_to_impact_*`, `space_constraint_start`, `passing_option_ease_*`, EPV against columns.
- Phases of play carry block height: high block (engage in opp. third), mid block (deepest-3 average in middle third), low block (deepest-3 in defensive third).
- Spec PDF (https://26560301.fs1.hubspotusercontent-eu1.net/hubfs/26560301/Guides/Dynamic%20Events/20250216%20-%20Dynamic%20Events%20CSV%20Specifications.pdf) could not be text-extracted (binary), so full definitions UNVERIFIED; check local reference_docs and tutorial 02.
- Not shipped (per the above): frame-level team shape/compactness/space control, defender-attacker marking assignment, per-defender responsibility, counterfactual positioning, and behaviour under tracking uncertainty (43% extrapolated).

## 5. Already done vs open gaps
| Topic | Already done | Open gap |
|---|---|---|
| Positional optimisation of defenders | Amar Shah (SA, xT-weighted pitch control + pressure), 2026 winner, in DataBallPy | Validation against what real defences did; objectives other than PC/pressure (DAS, lane cover); dynamics (opponent reacts); uncertainty |
| Pressing | SC pressing chains, OBE types, outcomes; unravelsports pressing intensity; Herold pressure; CMU 5-s turnover (UNVERIFIED) | Pressing as team coordination/cover shadows (who closes which option); cost of pressing (space left behind) |
| Line height / line breaks | SC columns (line height, line breaks, push/break line), CB high-line flags | Line synchrony/coordination, line behaviour vs ball-side shifts, tied to chance conceded |
| Compactness / shape descriptive | ElliottTDon 15-chart EDA; DataKnight1 dashboard; floodlight centroids/Voronoi | Evaluation of shape (does it predict anything?), not just description |
| Space control | Spearman PC (Soccermatics), floodlight Voronoi, DataBallPy | Space control with SkillCorner's extrapolated positions: robust/uncertainty-aware version |
| Marking | SC beaten by movement (events); no tracking-based marking assignment found | Man vs zone orientation per defender from tracking; Kim's untested hypothesis (local note) |
| Data-quality aware defence | None found (Verdon admits perf/quality gaps; DataKnight1 filters detection rate only) | Defensive metrics that carry the 43% extrapolation uncertainty |
| Defender decision-making | none found | Choice vs counterfactual (step up vs drop) with outcome |

## 6. Five candidate angles that look original
1. **Counterfactual "what should the line have done" audit**: for real moments (e.g. before SC-flagged line breaks), compare the actual defensive unit to nearby feasible configurations (Shah's SA machinery reused with cited licence) and test whether deviation from the optimum predicts dangerous line breaks / EPV against. Differs from Shah: validation on observed outcomes, not just proposing positions.
2. **Cover-shadow / passing-lane responsibility map**: per defender, which passing options (SC `passing_option` events) they deny by geometry vs by pressure; quantify "who is the pressing chain actually shielding". SC has chains but not lane-level attribution.
3. **Uncertainty-aware defensive shape**: propagate the ~43% extrapolated-position uncertainty into compactness/line-height/space-control metrics and show which published defensive metrics are unreliable in broadcast tracking. Open-source potential: a small "defensive metric reliability" toolkit. No competitor found doing this.
4. **Man vs zone orientation per defender from tracking** (shadowing correlation with nearest attacker, lagged), validated against SC "beaten by movement" and engagement events; tests Kim's zone-vs-man excess-area idea.
5. **Pressing cost-benefit: space conceded behind the press**: for each SC pressing chain, measure change in opponent-accessible danger zones (behind the first line) vs regain/forced-backward rewards, reporting teams that press efficiently vs recklessly.
Caveat: only 20 matches; check chosen angle against ElliottTDon's EDA and Shah's DataBallPy module before committing.
