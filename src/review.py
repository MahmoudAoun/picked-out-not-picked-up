"""Runner review: every runner left unmarked a second before a cross, for one match, one team or one player.

A coaching aid built on step 16 (`free_runners*.parquet`); run `python run_all.py` once first. Each review writes a
folder with `report.html` (open in any browser: summary tiles, the defenders the tool named, every unmarked runner,
runner cards and replays), `summary.md`, `runners.csv` (one row per unmarked runner), `cards/` and optionally
`replays/`. Counts are for review, not ratings: the numbers per match, team or player are small, and the 20-match
figures are given only as context. Entry point: `review.py` in the repo root.
"""
import html
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import polars as pl

from src.data.loading import PROCESSED_DIR, RAW_DIR, load_events

IN = PROCESSED_DIR / "crosses"
OUT = PROCESSED_DIR / "reviews"
PHASE = {"low_block": "a low block", "medium_block": "a medium block", "high_block": "a high block",
         "defending_transition": "a transition", "defending_quick_break": "a quick break", "defending_direct": "a direct attack",
         "chaotic": "chaotic play"}
COLUMNS = {  # runners.csv: column -> heading
    "match": "match", "period": "period", "time_end": "clock", "crossing_team": "attacking", "defending_team": "defending",
    "runner": "runner", "speed": "speed (m/s)", "status": "a second before", "best_placed_defender": "best-placed defender",
    "instruction": "instruction", "shift": "change needed (m)", "reachable": "within reach", "picked_up": "picked up by the cross",
    "targeted": "cross found him", "next_touch": "first touch", "runner_shot": "shot", "runner_xg": "xG", "runner_goal": "goal",
    "well_observed": "well observed", "phase": "defence (SkillCorner)",
}
CAVEAT = ("Counts for review, not ratings: the numbers are small, and the tool names the best-placed defender from positions a "
          "second before the cross only. A runner left free may be one the defence chose to leave. Exploratory (see the README).")
POSE_NOTE = ("Not in this review: body pose (could the defender see the runner?). SkillCorner's open body pose covers only 2 of "
             "the 20 matches, too few to review a team or a player; the README has a first look.")
HOW_TO = [
    ("Runner", "an attacker moving at 2 m/s or more, in or within 7 m of the box, a second before the cross is played."),
    ("Marked", "a defender goal-side of him (closer to goal) within 4 m. Unmarked: nobody within 4 m, or a defender near "
               "him but on the wrong side."),
    ("Best-placed defender", "the defender who needed the smallest change of course, in that second, to get goal-side within 4 m "
                             "of where the runner was heading. Within reach: a change no bigger than defenders made in 95% of the "
                             "last seconds before these crosses (2.2 m)."),
    ("Picked up by the cross", "a defender was goal-side within 4 m when the ball was played (whoever it was; overall, the named "
                               "defender did it 93% of the time)."),
    ("What followed", "whether the cross found the runner (SkillCorner's label), who had the first touch, and his shot and xG."),
]
CSS = """
:root{--ink:#191919;--ink2:#666;--line:#e6e6e6;--bg:#f7f7f5;--card:#fff;--att:#257de0;--def:#f47230}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:36px 24px 64px}
header{margin-bottom:20px}.eyebrow{font-size:12px;letter-spacing:.07em;text-transform:uppercase;color:var(--ink2)}
h1{font-size:30px;line-height:1.2;margin:6px 0 10px}h2{font-size:19px;margin:38px 0 6px}h3{font-size:15px;margin:22px 0 8px;color:var(--ink2)}
.lede{font-size:16px;max-width:760px;margin:0}.note{font-size:13px;color:var(--ink2);max-width:860px;margin:4px 0 12px}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 16px;margin-top:18px}
summary{cursor:pointer;font-weight:600}dl{margin:8px 0 2px}dt{font-weight:600;margin-top:8px}dd{margin:0;color:var(--ink2)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin-top:10px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.tile .v{font-size:30px;font-weight:650;line-height:1.1}.tile .l{font-size:13.5px;margin-top:4px}
.tile .c{font-size:12px;color:var(--ink2);margin-top:6px}
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}
table{width:100%;border-collapse:collapse;font-size:13px}th{background:#f1f1ef;text-align:left;font-weight:600;padding:8px 10px;vertical-align:bottom;line-height:1.3}
td{padding:7px 10px;border-top:1px solid var(--line);vertical-align:top}td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td.k{white-space:nowrap}th.n{text-align:right}
tr:hover td{background:#fafaf8}.no{color:#b3b3b3}
.chip{display:inline-block;padding:1px 9px;border-radius:999px;font-size:12px;white-space:nowrap;background:#eef4fd;color:#174a87}
.chip.wrong{background:#fdf0e8;color:#8a3d12}.chip.goal{background:#191919;color:#fff}.chip.out{background:#f1f1ef;color:#666}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(500px,1fr));gap:16px}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;scroll-margin-top:16px}
figure img,figure video{width:100%;border-radius:6px;display:block}figure video{margin-top:8px}
figcaption{font-size:13px;color:var(--ink2);padding:8px 4px 2px}figcaption b{color:var(--ink)}
a{color:#174a87}footer{margin-top:44px;padding-top:14px;border-top:1px solid var(--line);font-size:13px;color:var(--ink2)}
"""


@dataclass
class Section:
    """One block of a report: a heading, summary tiles (value, label, context) and the same summary as text lines."""
    head: str
    tiles: list[tuple[str, str, str]] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)


@lru_cache(maxsize=1)
def _matches() -> pl.DataFrame:
    with open(RAW_DIR / "matches.json", encoding="utf-8") as f:
        ms = json.load(f)
    return pl.DataFrame([{"match_id": m["id"], "date": m["date_time"][:10], "home_id": m["home_team"]["id"], "home": m["home_team"]["short_name"],
                          "away_id": m["away_team"]["id"], "away": m["away_team"]["short_name"]} for m in ms]).with_columns(
        (pl.col("home") + " vs " + pl.col("away") + " (" + pl.col("date") + ")").alias("match"))


def _with_teams(d: pl.DataFrame) -> pl.DataFrame:
    """Add attacking / defending team ids and names and a match label to rows with match_id and team_id (attacking)."""
    m = _matches()
    return (d.join(m.select("match_id", "match", "home_id", "home", "away_id", "away"), on="match_id", how="left")
            .with_columns(pl.when(pl.col("team_id") == pl.col("home_id")).then(pl.col("away_id")).otherwise(pl.col("home_id")).alias("def_team_id"),
                          pl.when(pl.col("team_id") == pl.col("home_id")).then(pl.col("home")).otherwise(pl.col("away")).alias("att_team"),
                          pl.when(pl.col("team_id") == pl.col("home_id")).then(pl.col("away")).otherwise(pl.col("home")).alias("def_team"))
            .drop("home_id", "home", "away_id", "away"))


@lru_cache(maxsize=1)
def tables() -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """(review, runners, crosses): unmarked runners (step 16 review), all runners a second before, and the 482 crosses with teams."""
    cc = pl.read_parquet(IN / "counter_check.parquet").select("match_id", "possession_id", "def_phase")
    teams = pl.concat([load_events(int(m)).filter(pl.col("event_id").is_in(cc.filter(pl.col("match_id") == m)["possession_id"].implode()))
                       .select(pl.lit(int(m)).cast(cc["match_id"].dtype).alias("match_id"), pl.col("event_id").alias("possession_id"), "team_id")
                       for m in cc["match_id"].unique().sort()])
    crosses = _with_teams(cc.join(teams, on=["match_id", "possession_id"], how="left"))
    phase = cc.select("match_id", "possession_id", pl.col("def_phase").replace_strict(PHASE, default="an unlabelled phase").alias("phase"))
    rev = (_with_teams(pl.read_parquet(IN / "free_runners_review.parquet"))
           .join(phase, on=["match_id", "possession_id"], how="left")
           .with_columns(pl.col("marked_x").alias("picked_up"), (pl.col("is_detected") & pl.col("near3_det").fill_null(False)).alias("well_observed")))
    free = _with_teams(pl.read_parquet(IN / "free_runners.parquet"))
    return rev, free, crosses


def summarise(free: pl.DataFrame, rev: pl.DataFrame, n_crosses: int) -> dict:
    """Numbers for one selection: `free` all its runners a second before, `rev` its unmarked runners, `n_crosses` crosses faced."""
    un_out = rev.filter(pl.col("targeted"))
    still = un_out.filter(~pl.col("picked_up"))
    mk_out = free.filter((pl.col("status") == "marked") & pl.col("targeted"))
    return {
        "crosses": n_crosses, "crosses_unmarked": rev.select("match_id", "possession_id").unique().height,
        "runners": free.height, "marked": int((free["status"] == "marked").sum()), "free": int((free["status"] == "free").sum()),
        "wrong_side": int((free["status"] == "wrong side").sum()), "unmarked": rev.height, "reachable": int(rev["reachable"].sum()),
        "picked_up": int(rev["picked_up"].sum()), "still_out": still.height, "still_won": int(still["won_ball"].sum()),
        "still_shots": int(still["runner_shot"].sum()), "still_xg": float(still["runner_xg"].sum()), "still_goals": int(still["runner_goal"].sum()),
        "marked_out": mk_out.height, "marked_won": int(mk_out["won_ball"].sum()),
    }


def _n(k: int, word: str) -> str:
    return f"{k} {word}{'' if k == 1 else 's'}"


def _pct(k: int, n: int) -> str:
    return "–" if n == 0 else f"{k / n:.0%}"


def summary_lines(s: dict, ref: dict) -> list[str]:
    """Plain-language summary of `summarise` output, with the 20-match figures `ref` as context."""
    n = s["runners"]
    return [
        f"- Open-play crosses faced: {s['crosses']}; with at least one runner unmarked a second before the cross: {s['crosses_unmarked']}.",
        f"- Runners a second before the cross: {n}. Marked (a defender goal-side within 4 m) {_pct(s['marked'], n)}, nobody within 4 m "
        f"{_pct(s['free'], n)}, a defender near but on the wrong side {_pct(s['wrong_side'], n)} "
        f"(all 20 matches: {_pct(ref['marked'], ref['runners'])} / {_pct(ref['free'], ref['runners'])} / {_pct(ref['wrong_side'], ref['runners'])}).",
        f"- Unmarked runners: {s['unmarked']}. A defender could reach {s['reachable']} ({_pct(s['reachable'], s['unmarked'])}; all 20 matches "
        f"{_pct(ref['reachable'], ref['unmarked'])}); picked up by the cross: {s['picked_up']} ({_pct(s['picked_up'], s['unmarked'])}; all 20 "
        f"matches {_pct(ref['picked_up'], ref['unmarked'])}).",
        f"- The cross found an unmarked runner who was still free {s['still_out']} times: he won the ball {s['still_won']} "
        f"({_pct(s['still_won'], s['still_out'])}; all 20 matches {_pct(ref['still_won'], ref['still_out'])}). Shots: {s['still_shots']}, "
        f"xG {s['still_xg']:.2f}, goals: {s['still_goals']}.",
        f"- The cross found a marked runner {s['marked_out']} times: he won the ball {s['marked_won']} ({_pct(s['marked_won'], s['marked_out'])}; "
        f"all 20 matches {_pct(ref['marked_won'], ref['marked_out'])}).",
    ]


def summary_tiles(s: dict, ref: dict) -> list[tuple[str, str, str]]:
    """The headline numbers as tiles: (value, what it is, context from all 20 matches)."""
    return [
        (str(s["crosses"]), "open-play crosses faced", f"{s['crosses_unmarked']} with a runner unmarked a second before"),
        (_pct(s["unmarked"], s["runners"]), f"of runners unmarked a second before ({s['unmarked']} of {s['runners']})",
         f"all 20 matches: {_pct(ref['unmarked'], ref['runners'])}"),
        (_pct(s["reachable"], s["unmarked"]), "of those, a defender could reach", f"all 20 matches: {_pct(ref['reachable'], ref['unmarked'])}"),
        (_pct(s["picked_up"], s["unmarked"]), "picked up by the time of the cross", f"all 20 matches: {_pct(ref['picked_up'], ref['unmarked'])}"),
        (f"{s['still_won']} of {s['still_out']}", "still free, found by the cross, and won the ball",
         f"all 20 matches: {_pct(ref['still_won'], ref['still_out'])} won it"),
        (str(s["still_goals"]), "goals by those runners", f"{_n(s['still_shots'], 'shot')}, xG {s['still_xg']:.2f}"),
    ]


@lru_cache(maxsize=1)
def _reference() -> dict:
    rev, free, crosses = tables()
    return summarise(free, rev, crosses.height)


def _defenders(rev: pl.DataFrame) -> pl.DataFrame:
    """Per named defender: the runners the tool named him for, and what happened to them."""
    d = (rev.group_by(pl.col("def_team").alias("team"), pl.col("best_placed_defender").alias("defender")).agg(
        pl.len().alias("runners named for"), pl.col("reachable").sum().alias("within his reach"),
        pl.col("shift").filter(pl.col("reachable")).median().round(1).alias("median change needed (m)"),
        pl.col("picked_up").sum().alias("picked up by the cross"),
        (pl.col("targeted") & ~pl.col("picked_up")).sum().alias("still free, found by the cross"),
        pl.col("runner_goal").sum().alias("goals by those runners"))
        .sort("team", "runners named for", "defender", descending=[False, True, False]))
    return d.drop("team") if d["team"].n_unique() == 1 else d


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()


def _key(r: dict) -> str:
    return f"{r['match_id']}_{r['period']}_{r['time_end'].replace(':', '-')}_{_slug(r['runner'])}"


def _cell(v) -> str:
    if v is True:
        return "yes"
    if v is False or v is None:
        return "<span class='no'>–</span>"
    return html.escape(str(v))


def _table(d: pl.DataFrame, numeric: set[str] = frozenset()) -> str:
    head = "".join(f"<th class='{'n' if c in numeric else ''}'>{html.escape(c)}</th>" for c in d.columns)
    body = "".join("<tr>" + "".join(f"<td class='{'n' if c in numeric else 'k'}'>{_cell(v)}</td>" for c, v in zip(d.columns, row)) + "</tr>"
                   for row in d.iter_rows())
    return f"<div class='tablewrap'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def _runner_table(rev: pl.DataFrame, figs: set[str], show_date: bool, show_defending: bool) -> str:
    """The runner list as HTML: status and outcome as chips, numbers right-aligned, a link to the card when there is one."""
    heads = (["date"] if show_date else []) + ["clock", "attacking"] + (["defending"] if show_defending else []) + [
        "runner", "speed", "a second before", "best-placed defender", "change needed", "picked up by the cross", "cross found him",
        "first touch", "shot (xG)", ""]
    dates = dict(_matches().select("match_id", "date").iter_rows())
    rows = []
    for r in rev.iter_rows(named=True):
        status = "<span class='chip'>nobody within 4 m</span>" if r["status"] == "free" else "<span class='chip wrong'>near, wrong side</span>"
        change = ("<span class='chip out'>out of reach</span>" if not r["reachable"] else "on course" if r["shift"] < 0.05 else f"{r['shift']:.1f} m")
        shot = (f"{r['runner_xg']:.2f}" + (" <span class='chip goal'>goal</span>" if r["runner_goal"] else "")) if r["runner_shot"] else _cell(None)
        k = _key(r)
        cells = ([dates.get(r["match_id"], "")] if show_date else []) + [f"{r['period']}H {html.escape(r['time_end'][:5])}",
                                                                         html.escape(r["att_team"])] + (
            [html.escape(r["def_team"])] if show_defending else []) + [f"<b>{html.escape(r['runner'])}</b>",
            f"{r['speed']:.1f} m/s", status, html.escape(r["best_placed_defender"] or "–"), change, _cell(r["picked_up"]),
            _cell(r["targeted"]), html.escape(r["next_touch"]) if r["targeted"] else _cell(None), shot,
            f"<a href='#{k}'>card</a>" if k in figs else ""]
        rows.append("<tr>" + "".join(f"<td class={'n' if h in ('speed', 'change needed', 'shot (xG)') else 'k' if h in ('date', 'clock', 'a second before') else ''}>{c}</td>"
                                     for h, c in zip(heads, cells)) + "</tr>")
    head = "".join(f"<th>{html.escape(h)}</th>" for h in heads)
    return f"<div class='tablewrap'><table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"


def _write(out: Path, title: str, eyebrow: str, lede: str, sections: list[Section], rev: pl.DataFrame,
           defenders: pl.DataFrame | None, cards: str, replays: int) -> Path:
    """Write runners.csv, summary.md, cards, replays and report.html for one review."""
    from src.visualization.card_v2 import runner_card_v2
    from src.visualization.replay import replay

    out.mkdir(parents=True, exist_ok=True)
    rev = rev.sort("match_id", "period", "t_cross")
    rev.select([c for c in COLUMNS if c in rev.columns]).with_columns(
        pl.col("speed").round(1), pl.col("shift").round(1), pl.col("runner_xg").round(2)).rename(COLUMNS).write_csv(out / "runners.csv")

    md = [f"# {title}", "", lede, ""]
    for s in sections:
        md += [f"## {s.head}", "", *s.lines, ""]
    if defenders is not None and defenders.height:
        md += ["## Defenders the tool named", "", "| " + " | ".join(defenders.columns) + " |", "|" + "---|" * len(defenders.columns)]
        md += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in defenders.iter_rows()] + [""]
    pick = {"all": rev, "picked": rev.filter(pl.col("targeted")), "none": rev.clear()}[cards]
    figs: dict[str, dict] = {}
    for r in pick.iter_rows(named=True):
        k = _key(r)
        runner_card_v2(r, out / "cards" / f"{k}.png", text="short", context=f"against {r['phase']} (SkillCorner's label)", dpi=110)
        figs[k] = {"r": r, "card": f"cards/{k}.png"}
    for r in rev.filter(pl.col("targeted")).sort("runner_xg", "speed", descending=True).head(replays).iter_rows(named=True):
        k = _key(r)
        path = replay(r, out / "replays" / f"{k}.mp4", dpi=100)
        figs.setdefault(k, {"r": r})["replay"] = f"replays/{path.name}"

    if figs:
        md += ["## The runners the cross found", ""]
        for f in figs.values():
            r = f["r"]
            head = f"{r['runner']}, {r['time_end']} ({r['crossing_team']} attacking)"
            md += [f"### {head}", ""]
            md += [f"![{head}]({f['card']})", ""] if "card" in f else []
            md += [f"[Replay (MP4)]({f['replay']})", ""] if "replay" in f else []
    md += [CAVEAT, "", POSE_NOTE, ""]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")

    p = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body><div class='wrap'>",
         f"<header><div class='eyebrow'>{html.escape(eyebrow)}</div><h1>{html.escape(title)}</h1><p class='lede'>{html.escape(lede)}</p>",
         "<details><summary>How to read this</summary><dl>" + "".join(f"<dt>{html.escape(a)}</dt><dd>{html.escape(b)}</dd>" for a, b in HOW_TO)
         + "</dl></details></header>"]
    for s in sections:
        p.append(f"<h2>{html.escape(s.head)}</h2>")
        if s.tiles:
            p.append("<div class='tiles'>" + "".join(f"<div class='tile'><div class='v'>{html.escape(v)}</div><div class='l'>{html.escape(l)}</div>"
                                                     f"<div class='c'>{html.escape(c)}</div></div>" for v, l, c in s.tiles) + "</div>")
        else:
            p.append("<ul>" + "".join(f"<li>{html.escape(t[2:])}</li>" for t in s.lines) + "</ul>")
    if defenders is not None and defenders.height:
        p += ["<h2>Defenders the tool named</h2>",
              "<p class='note'>For each runner left unmarked a second before the cross, the tool names one defender: the one who needed the "
              "smallest change of course to get goal-side of him. The last three columns say what happened to those runners: picked up by "
              "the cross (by anyone), still free when the cross found him, and the goals those runners scored.</p>",
              _table(defenders, numeric={c for c in defenders.columns if c not in ("team", "defender")})]
    p += [f"<h2>Every runner unmarked a second before the cross ({rev.height})</h2>",
          "<p class='note'>Change needed: the smallest change of course, in that second, that would have put a defender goal-side of him. "
          "Out of reach: no defender could have got there from a second before; he had to be picked up earlier, when the ball went wide.</p>",
          _runner_table(rev, set(figs), show_date=rev["match_id"].n_unique() > 1, show_defending=rev["def_team_id"].n_unique() > 1)]
    if figs:
        p += ["<h2>The runners the cross found</h2>", "<div class='cards'>"]
        for k, f in figs.items():
            r = f["r"]
            media = (f"<img src='{f['card']}' alt='runner card' loading='lazy'>" if "card" in f else "")
            media += (f"<video src='{f['replay']}' controls muted loop playsinline preload='metadata'></video>" if f.get("replay", "").endswith(".mp4")
                      else f"<img src='{f['replay']}' alt='replay'>" if "replay" in f else "")
            p.append(f"<figure id='{k}'>{media}<figcaption><b>{html.escape(r['runner'])}</b> · {html.escape(r['match'])} · {r['period']}H "
                     f"{html.escape(r['time_end'][:5])} · named defender {html.escape(r['best_placed_defender'] or '–')}</figcaption></figure>")
        p.append("</div>")
    p.append(f"<footer><p>{html.escape(CAVEAT)}</p><p>{html.escape(POSE_NOTE)}</p><p>Data: SkillCorner tracking, dynamic events and phases of "
             "play, A-League 2024/25 (20 matches). Made with <code>review.py</code>.</p></footer></div></body></html>")
    (out / "report.html").write_text("\n".join(p), encoding="utf-8")
    return out


def _team_section(head: str, t: int, match_ids: list[int] | None = None) -> Section:
    rev, free, crosses = tables()
    keep = (lambda d: d.filter(pl.col("def_team_id") == t) if match_ids is None else
            d.filter((pl.col("def_team_id") == t) & pl.col("match_id").is_in(match_ids)))
    s, ref = summarise(keep(free), keep(rev), keep(crosses).height), _reference()
    return Section(head, summary_tiles(s, ref), summary_lines(s, ref))


def review_match(match_id: int, out: Path | None = None, cards: str = "picked", replays: int = 0) -> Path:
    """Review one match: both teams defending crosses, every runner unmarked a second before, the defenders named."""
    rev, _, _ = tables()
    m = _matches().filter(pl.col("match_id") == match_id)
    if m.height == 0:
        raise ValueError(f"unknown match {match_id}; `python review.py list matches` shows them")
    m = m.row(0, named=True)
    sel = rev.filter(pl.col("match_id") == match_id)
    sections = [_team_section(f"{m['home']} defending crosses", m["home_id"], [match_id]),
                _team_section(f"{m['away']} defending crosses", m["away_id"], [match_id])]
    lede = ("Every runner left unmarked a second before an open-play cross, the defender best placed to pick him up, and what "
            "followed: a list to clip and show the players.")
    return _write(out or OUT / f"match_{match_id}", f"{m['home']} vs {m['away']}", f"Runner review · match · {m['date']}", lede,
                  sections, sel, _defenders(sel), cards, replays)


def find_team(name: str) -> tuple[int, str]:
    """Team id and name from a (partial, case-insensitive) team name."""
    m = _matches()
    teams = pl.concat([m.select(pl.col("home_id").alias("id"), pl.col("home").alias("name")),
                       m.select(pl.col("away_id").alias("id"), pl.col("away").alias("name"))]).unique()
    hit = teams.filter(pl.col("name").str.to_lowercase().str.contains(name.lower(), literal=True))
    if hit.height != 1:
        raise ValueError(f"'{name}' matches {hit['name'].to_list() or 'no team'}; `python review.py list teams` shows them")
    return hit["id"][0], hit["name"][0]


def review_team(team: str, out: Path | None = None, cards: str = "picked", replays: int = 0) -> Path:
    """Review one team defending crosses across its matches in the data: overall and per match, the defenders named, the list."""
    rev, _, _ = tables()
    tid, tname = find_team(team)
    sel = rev.filter(pl.col("def_team_id") == tid)
    ms = _matches().filter((pl.col("home_id") == tid) | (pl.col("away_id") == tid)).sort("date")
    sections = [_team_section(f"All {ms.height} matches", tid)]
    sections += [_team_section(m["match"], tid, [m["match_id"]]) for m in ms.iter_rows(named=True)]
    lede = (f"Every runner {tname} left unmarked a second before an open-play cross, the defender best placed to pick him up, and "
            "what followed: a list to clip and show the players.")
    return _write(out or OUT / f"team_{_slug(tname)}", f"{tname} defending crosses", "Runner review · team", lede, sections, sel,
                  _defenders(sel), cards, replays)


def find_player(name: str) -> tuple[int, str]:
    """Player id and short name from a (partial, case-insensitive) name, among runners and defenders in the review data."""
    rev, _, _ = tables()
    people = pl.concat([rev.select(pl.col("def_id").alias("id"), pl.col("best_placed_defender").alias("name")),
                        rev.select(pl.col("player_id").alias("id"), pl.col("runner").alias("name"))]).drop_nulls().unique()
    if name.isdigit():
        hit = people.filter(pl.col("id") == int(name))
    else:
        hit = people.filter(pl.col("name").str.to_lowercase().str.contains(name.lower(), literal=True)).unique("id")
    if hit.height != 1:
        raise ValueError(f"'{name}' matches {hit['name'].to_list()[:10] or 'nobody'}; give more of the name or the player id")
    return hit["id"][0], hit["name"][0]


def review_player(player: str, out: Path | None = None, cards: str = "picked", replays: int = 0) -> Path:
    """Review one player: as the defender the tool named for an unmarked runner, and as a runner himself."""
    rev, free, _ = tables()
    pid, pname = find_player(player)
    as_def = rev.filter(pl.col("def_id") == pid)
    as_run = free.filter(pl.col("player_id") == pid)
    run_un = rev.filter(pl.col("player_id") == pid)
    ref = _reference()
    reach = as_def.filter(pl.col("reachable"))["shift"].median()
    d = Section(f"{pname} as the best-placed defender", [
        (str(as_def.height), "unmarked runners the tool named him for", f"in {as_def['match_id'].n_unique()} match(es)"),
        (str(int(as_def["reachable"].sum())), "within his reach", f"median change needed {reach:.1f} m" if reach is not None else "–"),
        (str(int(as_def["picked_up"].sum())), "picked up by the cross (by anyone)", f"all 20 matches: {_pct(ref['picked_up'], ref['unmarked'])}"),
        (str(int((as_def["targeted"] & ~as_def["picked_up"]).sum())), "still free and found by the cross",
         f"{_n(int(as_def['runner_shot'].sum()), 'shot')}, {_n(int(as_def['runner_goal'].sum()), 'goal')}"),
    ] if as_def.height else [], [] if as_def.height else ["- Never named."])
    r = Section(f"{pname} as a runner", [
        (str(as_run.height), "runs into the box a second before a cross", ""),
        (_pct(run_un.height, as_run.height), "of them unmarked", f"all 20 matches: {_pct(ref['unmarked'], ref['runners'])}"),
        (str(int(as_run["targeted"].sum())), "times the cross found him", f"won the ball {int(as_run['won_ball'].sum())}"),
        (str(int(as_run["runner_goal"].sum())), "goals", f"shots {int(as_run['runner_shot'].sum())}"),
    ] if as_run.height else [], [] if as_run.height else ["- No runs found."])
    for s in (d, r):  # text version for summary.md
        s.lines = s.lines or [f"- {l}: {v}" + (f" ({c})" if c else "") for v, l, c in s.tiles]
    sel = pl.concat([as_def, run_un]).unique(["match_id", "possession_id", "player_id"], maintain_order=True)
    lede = f"The unmarked runners the tool named {pname} to pick up, and {pname}'s own runs, with what followed."
    return _write(out or OUT / f"player_{_slug(pname)}", pname, "Runner review · player", lede, [d, r], sel, None, cards, replays)
