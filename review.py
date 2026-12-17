"""Runner review for coaches: every runner left unmarked a second before a cross, by match, team or player.

Run `python run_all.py` once first (it builds the tables this reads). Then, from the repo root:
    python review.py list teams|matches
    python review.py match 1996436
    python review.py team "Macarthur"
    python review.py player "Adamson"
Options: --cards picked|all|none (runner cards; default: runners the cross found), --replays N (GIF replays of the N
runners with the highest xG; about 20 s each), --out DIR. Output: data/processed/reviews/<name>/report.html
(open in a browser), summary.md, runners.csv, cards/, replays/.
"""
import argparse
import sys
from pathlib import Path

import polars as pl

from src.review import _matches, review_match, review_player, review_team


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["match", "team", "player", "list"])
    ap.add_argument("what", help="match id, team name, player name or id; for list: teams or matches")
    ap.add_argument("--cards", choices=["picked", "all", "none"], default="picked")
    ap.add_argument("--replays", type=int, default=0)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.kind == "list":
        m = _matches().sort("date")
        if a.what == "teams":
            for t in sorted(set(m["home"]) | set(m["away"])):
                print(t)
        else:
            pl.Config.set_tbl_rows(50)
            print(m.select("match_id", "match"))
        return 0
    fn = {"match": lambda w: review_match(int(w), a.out, a.cards, a.replays), "team": lambda w: review_team(w, a.out, a.cards, a.replays),
          "player": lambda w: review_player(w, a.out, a.cards, a.replays)}[a.kind]
    try:
        out = fn(a.what)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    print((out / "summary.md").read_text(encoding="utf-8"))
    print(f"written: {out}/report.html, summary.md, runners.csv" + (", cards/" if a.cards != "none" else "") + (", replays/" if a.replays else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
