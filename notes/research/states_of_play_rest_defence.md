# States of play and rest defence: definitions in the literature and SkillCorner spec

Compiled 2026-10-18. Only sources actually opened (WebFetch or local PDF text extraction) are listed as "opened". Items labelled **UNVERIFIED** were seen only in search-result snippets or secondary summaries, or are paywalled/blocked. Does not repeat `data_schema.md` or `local_extra_finished.md`.

Implementability key: **Y** = implementable with SkillCorner (10 Hz tracking, dynamic events, phases_of_play); **P** = partly; **N** = not.

---

## A. Rest defence / defensive balance / counter-pressing

### A1. Forcher, Forcher, Altmann, Jekauc, Kempe (2023). "The Success Factors of Rest Defense in Soccer: A Mixed-Methods Approach of Expert Interviews, Tracking Data, and Machine Learning." J Sports Sci Med 22(4):707-725. DOI 10.52082/jssm.2023.707. https://pmc.ncbi.nlm.nih.gov/articles/PMC10690503/ (opened; fetch covered first ~100k of 141k chars, so the last third, probably discussion and references, was not read)
- **Definition (quoted from abstract):** rest defence is "the positioning of the deepest defenders during ball possession to prevent an opposing counterattack after a ball loss." The paper states no generally accepted scientific definition existed.
- **Ball loss trigger:** possession changes while the ball stays in play and the gaining team makes at least one intentional on-ball action (event data; this excludes deflections). Study sample restricted to losses in the opponent's attacking third where the opponent's midfield line was overplayed.
- **Which players count (operationalisation):** every player, attackers and defenders, inside a zone 10 m in front of the deepest defender, evaluated at the moment of ball loss. The resulting zone members were 70.1% CBs, 13.4% wide defenders, 9.5% CMs, 5.9% wide midfielders. Experts said the set depends on formation, opponent and ball position; the weak-side full-back and the goalkeeper are sometimes included.
- **Window:** 12 s after ball loss (taken from Bauer and Anzer 2021). Experts disagreed on when the transition ends: until the opposing attack ends, until the first opposing pass, or about 5-10 s.
- **Outcome label:** success = ball regained within 12 s; failure = opposing shot within 12 s; everything else excluded (451 of 2,951 situations). 2,425 successes vs 75 failures were modelled (about 97% / 3%).
- **Features:** numerical superiority in the zone (defenders minus attackers; mean 1.69), defender pressure on attackers (Andrienko-style, 0-100%), closest defender-attacker distance, convex-hull area/length/width/spread of the zone defenders, depth of the deepest defender from own goal line (mean 43.6 m), Voronoi space control, counter-attack duration/actions/passes.
- **Findings:** counter-attack duration (i.e. how fast the ball is regained) was the top predictor; depth ranked 4th, numerical superiority 5th, compactness 7th-10th, pressure weak. AdaBoost AUC only 0.60 (accuracy 0.97 is inflated by class imbalance).
- **Data:** TRACAB 25 Hz, DFL events, 153 Bundesliga matches 2020/21.
- **SkillCorner implementable?** **P/Y.** Zone and geometry features are computable from 10 Hz tracking at the moment of loss. Caveats: about 42% of positions are extrapolated and about 22% of in-period frames are empty (`data_schema.md`), so the 10 m zone membership will be noisy; event-based "intentional on-ball action" maps to `player_possession` start_type (pass_interception, recovery) and `end_type` (possession_loss).

### A2. Peters, Parmar, Davies, James (2026 per record; DOI prefix suggests 2025). "A rule-based approach to classify counterpressing: analysis of its risks and relationship with rest defence." Int J Perform Anal Sport 26(1):206-222. DOI 10.1080/24748668.2025.2473799. https://sponet.de/sponet/Record/4097608 (opened: bibliographic record and abstract only; tandfonline full text returned 403, so the precise rest-defence zone rule was NOT seen)
- 380 EPL matches 2020/21, 12,460 possession sequences. "Rest Defence" variable defined by a rules-based approach after practitioner consultation (zone definition **UNVERIFIED**, not in abstract).
- Findings: number of players in the rest-defence zone related to shots conceded (p < 0.05) and territory conceded (p < 0.001) after possession loss in the opponent's final third. Rest-defence organisation did not significantly relate to counterpress initiation (p = 0.11). Counterpressing did not significantly reduce shots (p = 0.1) and territory conceded was higher with counterpress (p < 0.01).
- Relevance: a direct disagreement with the coaching claim that rest defence enables counter-press; also loss location restricted to opponent's final third (same as A1).

### A3. Bauer and Anzer (2021). "Data-driven detection of counterpressing in professional football." Data Min Knowl Disc 35(5):2009-2049. DOI 10.1007/s10618-021-00763-7. https://link.springer.com/article/10.1007/s10618-021-00763-7 (opened; about 100k of 132k chars read)
- **Defensive transition:** the period when a team "has lost possession but is not yet into their ideal defensive formation."
- **Counterpressing:** a team counterpresses if "at least one player exerts (spatio and/or temporal) pressure on the ball carrier, or on the opponents close to the ball."
- **Possession:** a team has possession from the first controlled touch until the ball goes out or an opponent controls it; for interceptions the change is timed at the interceptor's first touch. Set-piece starts and stoppage endings are excluded; effective playing time only.
- **Windows:** features computed on the first 2 s after loss; individual possession time over first 3 s; success = ball regained within 5 s; shots/goals credited to the counterpress within the next 20 s.
- **Data:** 25 Hz tracking and event data, 11,108 labelled defensive turnovers from 97 matches (3,196 counterpress), 134 expert-defined features including number of players in front of / behind the ball. Inter-labeller pairwise accuracy 82.0%. XGBoost AUC 87.4% (from search snippet, not re-verified in the fetched text).
- The "four or more players behind the ball" claim attributed to this paper in a search summary is **UNVERIFIED** (A1 cites it but I did not read that passage in Bauer and Anzer).
- **SkillCorner implementable?** **P.** 10 Hz tracking supports the 2-3 s feature windows (20-30 frames). SkillCorner also ships its own counter_press label (B2).

### A4. Dash, Ide, Umemoto, Amino, Fujii (2025). "Prediction-based evaluation of back-four defense with spatial control in soccer." arXiv 2511.06191. https://arxiv.org/html/2511.06191v1 (opened)
- Does not use the term rest defence. SkillCorner tracking (reported as 25 Hz; our data is 10 Hz, so check the version/interpolation) plus StatsBomb events; LaLiga 2023/24, 73 Barcelona/Real Madrid matches, 2,413 sequences.
- **Possession loss:** turnover from direct opponent interaction (tackle, interception); unforced errors and GK distribution errors excluded; losses restricted to the defensive third.
- **Sequence:** 10 events after the loss; analysis window 2.4 s (30 frames either side of the matched frame). Back four = four outfield defenders closest to own goal line.
- **Outcome:** failure = opponent enters the penalty area, shoots, or scores; otherwise success (1,434 failed / 979 successful).
- **Features:** relative line height (ball x minus mean x of four deepest defenders) was the strongest effect (partial eta-squared 0.153); Stretch Index, Pressure Index (attackers within 3 m of a defender), Space Score. XGBoost AUC 0.70-0.72.
- Internal inconsistency in the paper: "final 35 m" restriction vs a criterion that the ball is at least 70 m from own goal line. This is the closest prior work to our setup (SkillCorner tracking, defender-only features, loss in own third), and the outcome label (box entry/shot) is different from Forcher (regain/shot).

### A5. Practitioner definitions (opened)
- **Coaches' Voice (8 Mar 2024), https://learning.coachesvoice.com/?p=71763 :** rest defence = the "actions, positioning, roles and responsibilities" of the players left behind while the team attacks. Typically five attack and five form the rest defence (four if six commit forward). Usually a 2-3 or 3-2 two-line shape: a higher line (mostly defensive midfielders) to close space around the ball and counter-press, and a deeper line (defenders) to cover long balls; often "plus-one" vs opposing forwards. No quantitative threshold.
- **FIFA Training Centre, Olympic Football Tournament 2021, https://fifatrainingcentre.com/en/game/tournaments/olympic-football-tournament/moft/rest-defence.php :** rest defence = "the defensive structure a team adopts when in control of the ball"; qualitative (Spain's box with two CBs, a CM and an inverted full-back). No number or metric.
- **Sportplan (www.sportplan.net)**: appeared in search only; articles not opened and figures like the "15-yard CB limit" have no research backing per the search summary. **UNVERIFIED, do not cite.**
- **Impect:** searched; no published "rest defence" metric found. Impect defensive-transition profile (via third-party Griffis Analysis snippet, not opened) uses opponent packing, line beaten, opponent passing accuracy and xGA. **UNVERIFIED.**
- **StatsBomb (Will Morgan, 20 May 2018), https://blogarchive.statsbomb.com/articles/soccer/how-statsbomb-data-helps-measure-counter-pressing/ :** counter-press = pressure applied after a change of possession; five seconds as the window; pressure event triggered when a player is within 5 yards of the opponent in possession (max 10). Possession loss not separately defined; open-play possessions starting outside own defensive third. No rest-defence definition.

### A6. Attacking-transition / "balance" concept (secondary)
- Tenga et al. (2009; 2010a; 2010b) define counter-attack in terms of the opponent's "degree of imbalance" (see C). This is the closest academic basis for "defensive balance": the defence is balanced if it can regain organisation before the attack penetrates. Tenga's papers were NOT opened; quote is via Matsuoka et al. (C3).
- Vogelbein et al. (2014) defensive reaction time (time to regain the ball) and Casal et al. (2016) defensive transitions at the 2010 World Cup: known only from a search snippet. **UNVERIFIED.**

---

## B. How phases are formally defined (provider specs)

### B1. SkillCorner Phases of Play CSV Specifications (2025-02-16). https://26560301.fs1.hubspotusercontent-eu1.net/hubfs/26560301/Guides/Phases%20of%20Play/20250216%20-%20Phases%20of%20Play%20CSV%20Specifications.pdf (opened; text extracted locally with PyMuPDF; linked from https://skillcorner.github.io/opendata/)
- Generated from SkillCorner Tracking v3; provided only for matches with quality index above 4 for players and ball and enough Wyscout event matching. Phases exist only when the ball is in play. Each in-possession phase pairs with an out-of-possession phase.
- **Team possession rules:** (1) a player with possession puts their team in possession; (2) two consecutive possessions by the same team keep possession in between; (3) possession switches to the other team at the start of their player possession; (4) no player-possession/set-piece/goal event for more than 30 s means ball out of bounds.
- **In possession / out of possession pairs (verbatim logic, paraphrased):**
  - Build up / High block: ball in own third; ball carrier under pressure or opponents positioned and staying very high.
  - Create / Medium block: default, typically middle third; also own defensive third if carrier not pressed, or attacking third if the opponent's last line is away from its penalty area.
  - Finish / Low block: ball in the final or middle third, defensive line close to the penalty area, established possession for at least 1 s.
  - Direct / Defending direct: starts with a long pass (32+ m along x, not a switch) from own half to a player, until reception.
  - Quick break / Defending quick break: starts with regaining possession in the opponent's half, followed by rapid progression.
  - Transition / Defending transition: starts with regaining possession in own half, followed by rapid progression.
  - Set play / Defending set play: corners, free kicks, long throws into the box; ends when the opposition establishes clear possession, ball cleared to the defending half, ball out, or 20 s after the set piece. Quick free kicks in own half and free kicks without a cross within 10 s are excluded.
  - Chaotic / Chaotic: short contested possession; avoids the label only with at least three passes (with at most one header) or at least 5 s of possession; clearances under pressure are always chaotic.
  - "Disruption": a short defender touch (e.g. blocked shot, failed clearance) does not end the phase; the phase index is kept.
- **Numeric thresholds not in the spec:** "rapid progression", "under pressure", "very high", "close to the penalty area" and "defensive line position" are model outputs (ML on tracking) and not published as numbers.
- **Columns useful here:** `team_possession_loss_in_phase` (does the team lose possession at the end of this phase), `team_possession_lead_to_shot/goal`, `n_player_possessions_in_phase`, start/end ball x,y, channel, third, `penalty_area_start/end`, and team width/length of both teams at phase start and end.
- **Important consequence:** there is no phase labelled "rest defence" or "defending after loss". The team that loses the ball gets whichever block/transition label the new possessor's phase implies (e.g. `defending_transition` only when the opponent regained in THEIR half and progresses rapidly, `defending_quick_break` when the regain was in the opponent's half). Phase labels are attributed from the opponent's perspective after the change, so "chaotic" can occur right after a loss. **Y** for use as a covariate/stratifier.

### B2. SkillCorner Dynamic Events CSV Specifications (2025-02-16). https://26560301.fs1.hubspotusercontent-eu1.net/hubfs/26560301/Guides/Dynamic%20Events/20250216%20-%20Dynamic%20Events%20CSV%20Specifications.pdf (opened; text extracted locally; 89 pages, searched by keyword and read for sections cited, not read end to end)
- **player_possession `end_type`:** pass, shot, clearance, foul_suffered, possession_loss, unknown, direct_regain, indirect_regain, direct_disruption, indirect_disruption, foul_committed. `start_type` includes pass_interception, recovery, keep_possession, etc. Also `first_/last_player_possession_in_team_possession`, `lead_to_different_phase`, `team_possession_loss_in_phase`.
- **lead_to_shot / lead_to_goal:** TRUE if a shot / goal occurs within 10 s after the end of the event (spec text). Separate from the phase-level `team_possession_lead_to_shot` (shot at any time during the team possession).
- **On-ball engagement types:** pressing, pressure, recovery_press, counter_press, other. **Counter press:** "After a team loses possession in open play, a defender must apply pressure to the team in possession within 3 seconds of the ball being turned over." Any engagement type counts. Pressing chains: two possessions with pressing/counter/recovery press within 4 s, only in build up, direct or create phases; a chain breaks when an attacker carries forward 15 m or more and has fewer than 8 defenders ahead at the end of the carry (the only SkillCorner "defenders ahead/behind the ball" threshold).
- **Contested duels** where the defender is already close when the ball is turned over are "other", not pressure.
- **EPV (player_possession rows only):** possession_epv_*; "chances for a team to score within the next 90 seconds or before the ball goes out of play" (model description). Also xloss/xshot per possession (GNN-LSTM progression model), `overall_pressure_*`, `time_to_impact_*`.
- **Defensive structure for line-break logic:** line = block of 2 or more players fitting a template; no structure given when 2 players are missing or the "organised_defense" model says False (excluded: counter-attack and chaotic phases). Players speed filtering needs at least 5 detected frames.
- Orientation: attributes assume the possessing team attacks left to right; origin at pitch centre; metres.
- The public site pages do not carry the definitions (https://skillcorner.github.io/opendata/ , https://github.com/SkillCorner/opendata opened; they only link the PDFs). https://skillcorner.com/api/docs returned only a title. SkillCorner blog https://skillcorner.com/blog/gi-oop (opened) names counter-presses, recovery runs, jockeying and pressing chains with no definitions.

### B3. Other providers and frameworks
- **Wyscout data glossary, https://dataglossary.wyscout.com/attack/ (opened):** an attack is a possession of the team; open-play attack needs at least one successful action in the opposition final third; counterattack = "a quick switch from defense to attack after a turnover, aimed at catching the opponent before they reset their defensive shape"; positional attack = open-play attack that is not a counterattack; set-piece attack starts from corner or free-kick cross. Entries "Loss", "Recovery", "Counterpressing recovery", "Transition" exist but had no definitions in the fetched page. No numeric counterattack criterion given.
- **StatsBomb, "On the anatomy of a counter-attack" (Will Morgan, 3 Jul 2017), https://blogarchive.statsbomb.com/articles/soccer/on-the-anatomy-of-a-counter-attack/ (opened):** no formal definition; "fast attacks from deep" found by (unspecified) cluster analysis of Opta shots; counter-attacks are "likely a subset". About 23% of shots, 10.7% conversion.
- **Opta fast-break definition:** not found. **UNVERIFIED / not located.**
- **Impect, Hudl:** no public phase or rest-defence definitions found. Not opened.
- **FIFA nine phases (Build up, Progression, Final third, Counter-attack, High press, Mid block, Low block, Counter-press, Recovery):** list seen on https://openstarlab.readthedocs.io/en/latest/PhaseLearn_Modeling/Sports/Soccer/phase.html (opened), which gives no definitions or thresholds and points to FIFA "Enhanced Football Intelligence" (document not opened). Search snippets of FIFA futsal/beach pages with block definitions are for other sports and are **UNVERIFIED** as football definitions.
- **FA Learning, "What are the game phases in football":** appeared in search; not opened.
- **Matsuoka et al., "Causal Structure of Counter Attack Skill in Soccer", Football Science 19:114-123 (2022), https://www.shobix.co.jp/jssf/tempfiles/journal/2022/222.pdf (opened via local text extraction; the first-author name appears only as "Matsuoka, H. et al."):** possession start = ball gain from the opponent (plus goal kicks and throw-ins); end = loss to the opponent, ball out, or shot/goal; set pieces from free kicks/corners excluded; possession continues if an opponent merely touches the ball. Wyscout video, 275 counter-attacks. See C3.
- **Soccerment (via Bauer and Anzer, 12 s):** a Soccerment article reportedly uses xG created within 12 s of a counterpress recovery; not opened. **UNVERIFIED.**
- **Forcher et al. 2025 (via Substack), https://thexgfootballclub.substack.com/p/measuring-the-chaos-after-losing (opened; secondary source, the underlying paper in Int J Sports Sci Coach was not opened):** offensive transition starts with a ball gain in open play with at least one successful on-ball action; it ends when the ball goes out, the opponent wins it back, or possession becomes controlled (two consecutive backward passes, or two actions while all 10 opposing outfield players are behind the ball). Targets: xBG = defending team regains within 5 s; EPV = goal within 10 s. Cited numbers (AUC 0.88 / 0.64) are as reported by the Substack.

---

## C. Possession loss, transition duration, counter-attack and outcome labels

| Source | Loss/regain trigger | Window | Outcome label | Notes |
|---|---|---|---|---|
| Forcher et al. 2023 (A1) | possession change with intentional on-ball action; loss in opp attacking third | 12 s | regain (success) vs shot (failure); others dropped | 3% failure rate; discard of 15% unlabelled |
| Bauer and Anzer 2021 (A3) | first controlled touch of opponent; set pieces/stoppages excluded | features 2 s; regain within 5 s; shots credited within 20 s | counterpress (expert-labelled) | success=5 s regain |
| Dash et al. 2025 (A4) | direct-opponent-interaction turnover in own third | 2.4 s feature window; 10 events | box entry/shot/goal = failure | SkillCorner + StatsBomb |
| Forcher et al. 2025 via Substack (B3) | open-play gain | 5 s (regain), 10 s (goal) | xBG, EPV | secondary source |
| StatsBomb 2018 (A5) | change of possession, open play, outside own def. third | 5 s | pressure within 5 s | |
| SkillCorner counter_press (B2) | loss in open play | 3 s to first pressure | engagement type | any engagement type counts |
| SkillCorner lead_to_shot (B2) | end of event | 10 s | shot/goal | event-level |
| SkillCorner phase (B1) | change of team possession | n/a | `team_possession_lead_to_shot/goal`, `team_possession_loss_in_phase` | phase-level |
| Bekkers and Sahasrabudhe 2024 | rule-based on-ball events (rules in appendix; NOT visible in arXiv html v2 either) | n/a | success = ball into opponent's penalty area by completed pass or on-ball run; frames labelled 1/0, non-counterattack frames omitted | https://arxiv.org/html/2411.17450v2 (opened); developed with USWNT/USMNT analysts |
| Tenga et al. via Matsuoka et al. (C3) | starts by winning the ball in play | none ("progress relatively quickly") | qualitative imbalance; first/second penetrative pass or dribble | not numeric |
| "8-second rule" (World Cup 2010 analysis, via search snippet) | gain of possession | 8 s to create a chance | chance created | **UNVERIFIED** |
| Wyscout glossary (B3) | turnover | none | n/a | qualitative |

---

## D. Prior quantitative work on rest defence / defensive transition from tracking

1. Forcher et al. 2023 (A1): tracking-based, rest-defence zone, ML (AUC 0.60). Only study found that uses the term with tracking data.
2. Bauer and Anzer 2021 (A3): tracking-based detection of counterpress.
3. Dash et al. 2025 (A4): SkillCorner tracking, back-four line height and spatial control; AUC about 0.70.
4. Peters et al. (A2): event/rule-based rest-defence zone count vs shots/territory conceded (no tracking confirmed; full text not read).
5. Ogawa, Umemoto, Fujii (2025). "Pitch-wide space evaluation for soccer transitions" (arXiv 2505.14711; title in PDF is "Pitch-wide space evaluation..."; arXiv listing says "Space evaluation at the starting point of soccer transitions"). https://arxiv.org/pdf/2505.14711 (opened via local text; only the introduction and part of the method read). OBPV extends OBSO with a pitch-wide field value model; La Liga 2023/24 tracking and event data. Attacker-side space evaluation, not a defensive structure model.
6. KIT dissertation on defensive play with tracking data, https://publikationen.bibliothek.kit.edu/1000173445/154142318 : connection refused when opened. Content known only from a search snippet (rest defence success = control of deep space and dangerous counterattackers). **UNVERIFIED.**
7. Forcher et al. 2025 xBG/EPV (B3, via Substack, secondary).
8. Bekkers and Sahasrabudhe 2024: attacker-side counterattack success; defender-node features dominate importance (already in `local_extra_finished.md`).

Gap: no source found that models a counterfactual defender position in rest defence (defender repositioning with a value model) in a transition state; Dash et al. is closest in feature set, TacticAI (already in local notes) in method.

---

## E. Recommended operational definition: rest defence at possession loss (SkillCorner)

All numbers below are FREE PARAMETERS to test, with a proposed default and a sensitivity range. Nothing below is established in the literature unless a source is cited.

**E1. Trigger (possession loss event).** Team A loses possession in open play when a `player_possession` row of Team A has `end_type == possession_loss` (or `team_possession_loss_in_phase == True` at the last player possession of the team possession) and the next `player_possession` belongs to Team B with `start_type` in {pass_interception, recovery} (exclude set-piece start types and foul/out-of-play endings). Frame t0 = `frame_start` of Team B's possession (this matches SkillCorner rule 3 for possession change and Bauer and Anzer's first-touch timing for interceptions).
- P1 `min_regain_possession`: require Team B possession lasts at least k player-possession events or at least s seconds (default 1 possession, test 0.5-1 s) to drop deflections (Forcher excludes unintentional touches).
- P2 `exclude_disruption`: drop situations with SkillCorner "disruption" (default True).
- P3 `loss_zone`: which third of the pitch the loss is in. Literature disagrees (Forcher/Peters: opponent attacking third; Dash: own defensive third; Bauer: outside own defensive third). Default: Team A's loss x in the middle or attacking third (i.e. Team A has players committed forward), test each third separately.
- P4 `data_quality_mask`: minimum share of detected (non-extrapolated) players in frames t0..t0+W (default at least 8 of 22 detected near the ball and at least 3 of the deepest 5 defenders detected). Required because of data_schema findings; test thresholds.
- P5 `min_prior_possession`: require Team A to have had possession for at least N s before the loss (default 5 s) so that "rest defence" was set while attacking rather than a chaotic loss.

**E2. Who counts as rest defenders (Team A, the team that lost the ball).** Three alternative operationalisations, compared:
- (R1, Forcher-style) all Team A outfield players within d_zone metres in front of Team A's deepest outfield player at t0 (default d_zone = 10 m; test 5-20 m).
- (R2, count/line-based) the K Team A outfield players closest to own goal line at t0 (default K = 4; test 3-6; also K determined by "players behind the ball" = Team A outfield players with x behind the ball x minus a tolerance m_ball, default 0 m).
- (R3, role-based) Team A players behind the ball (as R2) plus any player within r_press metres of the ball who could counter-press (default 5 m). This lets counter-press and rest defence be separated: counter-press group (near ball) vs rest group (behind ball), as in Coaches' Voice's higher/deeper lines.
- Goalkeeper excluded by default (P6 `include_gk`, test both).
- Opponent threat set: Team B players within d_att of or ahead of the rest-defence line, plus the ball carrier (default d_att = 10 m; Forcher counts attackers in the same zone).

**E3. Time windows.**
- Observation instant for state features: t0 and t0 + 1 s, t0 + 2 s (Bauer and Anzer use the first 2 s). Parameter W_feat in {0, 1, 2, 3} s.
- Outcome horizon: H in {5, 8, 10, 12} s from t0 (candidates from Bauer and Anzer 5 s; Forcher 12 s; Dash 10 events; SkillCorner `lead_to_shot` 10 s; StatsBomb 5 s). Primary default 10 s because it is the SkillCorner native `lead_to_shot` horizon.
- Stop early if: ball out of play, stoppage/foul, or Team A regains and holds possession (P7 `hold_regain`: at least 2 s of possession).

**E4. Outcome label(s) (report all; no single winner is established).**
- Y_regain: Team A regains possession within H s (event-based: Team A `player_possession` start within H with start_type recovery/interception; or SkillCorner `pressing_chain_end_type = regain` / `end_type = direct_regain`).
- Y_shot: Team B shot within H s (use `lead_to_shot` of the Team B possession-ending event or phase-level `team_possession_lead_to_shot`).
- Y_box (Bekkers/Dash-style): Team B ball in Team A penalty area within H s (ball tracking, or `penalty_area_end` of the phase, which is TRUE if the end location is in the penalty area of the out-of-possession team).
- Y_epv (continuous, preferred to avoid the 3% positive rate seen by Forcher): `possession_epv_against`/`for` change, or Team B EPV at the end of its possession minus EPV at start (EPV is only on `player_possession` rows). Check that the EPV horizon (90 s per spec) is not too long relative to H.
- Y_phase: whether Team B's phase after the loss becomes `quick_break`, `transition` or `direct` (SkillCorner-native counter-attack proxy; but note quick_break/transition require "rapid progression" and are defined only in the possessing team's phase terms).
- Primary suggested composite: failure = Y_shot or Y_box within H; success = Y_regain without Y_shot/Y_box; other = "contained" (neither), instead of dropping it as Forcher does. Test sensitivity of conclusions to dropping vs keeping this class.

**E5. Free-parameter list (every threshold).**
d_zone (10 m), K (4), m_ball (0 m), r_press (5 m), d_att (10 m), include_gk (False), loss_zone, min_prior_possession (5 s), min_regain_possession, W_feat (0-3 s), H (5-12 s), hold_regain (2 s), data_quality_mask (detected players), extrapolated-frame handling (drop vs include), ball-carrier-under-pressure threshold (use SkillCorner `overall_pressure_*` instead of own distance), counter-press delay (3 s per SkillCorner; Bauer 2 s feature window), "dangerous attacker" definition (e.g. attackers ahead of ball or ahead of last line; speed threshold on derived velocity), exclusion of set-piece/transition-type phases at t0, treatment of "chaotic" phases (include/exclude).

**E6. Implementation notes for SkillCorner.**
- Tracking has no team label and no velocity; derive speed; only about 58% detected positions (`data_schema.md`), so frames are noisy. Phase and event coordinates are in each row's attacking frame while tracking is in broadcast orientation (flips at half time) according to a third-party repo summary (search result, **UNVERIFIED**, check).
- `matches.json` match 1953632 listed `not_started`; check before use.
- With only 20 matches, expect a few hundred qualifying losses at most (count them first; Forcher had 2,951 from 153 matches, so expect about 400 at the same rate and fewer with a stricter filter). Use match-grouped CV.

---

## F. Definitional disagreements in the literature

1. **Rest defence = which players?** "deepest defenders" (Forcher abstract) vs "players left behind when team attacks, usually five" (Coaches' Voice) vs "defensive structure a team adopts when in control of the ball" (FIFA) vs a fixed spatial zone 10 m in front of the deepest defender, populated by attackers as well (Forcher operationalisation).
2. **Concept boundary with counter-press.** Review-style framing (Forcher paper) separates counter-press (pressure near ball) from rest defence (players behind ball); coaches describe rest defence as enabling counter-press; Peters et al. find no significant association (p = 0.11). SkillCorner has counter_press as an engagement label but no rest defence label.
3. **Loss location.** Opponent attacking third (Forcher; Peters), own defensive third (Dash), outside own defensive third (Bauer; StatsBomb).
4. **Transition end / horizon.** 2 s features, 3 s (SkillCorner counter press), 5 s (StatsBomb, Bauer success, Forcher 2025), 8 s (World Cup "8-second rule", UNVERIFIED), 10 s (SkillCorner lead_to_shot; EPV), 12 s (Forcher 2023), 20 s (Bauer shot credit), until the attack ends (some experts). Experts in Forcher disagreed explicitly.
5. **Outcome label.** Regain (Bauer, Forcher 2023 success, xBG), shot (Forcher failure, SkillCorner lead_to_shot), box entry (Dash, Bekkers), goal/EPV (Forcher 2025), unlabelled middle class dropped (Forcher) vs forced binary (Dash).
6. **What a counter-attack is.** Qualitative imbalance/penetration (Tenga), quick switch after turnover (Wyscout), "fast and direct from the defensive zone" shot cluster (StatsBomb 2017), regain plus rapid progression with own-half/opponent-half split (SkillCorner transition vs quick_break), event-rule detector validated with national-team analysts (Bekkers; rules unseen).
7. **Ball loss definition.** Possession change with intentional action (Forcher), first controlled touch with interception timed at first touch (Bauer), direct opponent interaction only, excluding unforced errors and GK errors (Dash), SkillCorner player_possession boundary with 30 s no-event rule and disruption handling.
8. **"Behind the ball".** Number-of-players-behind-ball features (Bauer; "4 or more", UNVERIFIED) vs SkillCorner's "fewer than 8 defenders ahead of the carrier" for fast-break (a different criterion) vs Dash's line-height relative to the ball.
9. **Effect of depth.** Forcher: deeper rest defence ranked 4th (direction needs checking in the full text; the fetched summary did not state sign); Dash: relative line height the strongest effect. Directions and normalisation differ (absolute vs relative to ball).
10. **Frame rate / provider labelling.** SkillCorner tracking is described as 25 Hz in Dash et al. but 10 Hz in our data and in the Bekkers paper; check which version is used before borrowing 25 Hz-based windows.
