"""Reproduce every number and figure of the entry with one command, from the repo root:

    python run_all.py              # downloads the data if missing, then runs every step in order
    python run_all.py --from 11    # resume from a step, in the order below (earlier outputs must exist)

Set-up in a clean environment: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`, then run
this file with that interpreter. Each step is a numbered script in notebooks/; its printed output is saved in
data/processed/logs/<step>.log, tables and intermediate files in data/processed/, figures in figures/.

The confirmation (07) was run once, on 2026-12-10, and refuses to run when its output exists: it is skipped
here in that case. In a clean checkout it runs and reproduces that run (same script, same seed). Scripts 01-02
belong to the dropped rest-defence idea and are not part of the entry.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ("03_gates_crosses", "crosses, runners, duels and the xG model (gates G1-G6)"),
    ("04_k1", "K1: does being free get you picked out? (failed, reported)"),
    ("05_who_is_picked_out", "discovery: the run decides who is picked out"),
    ("06_goal_counts", "goals in the 20 matches and goals after crosses"),
    ("07_confirmation", "H1-H3 on the 10 held-out matches (run once)"),
    ("08_full_results", "held-out and 20-match tables"),
    ("09_funnel", "funnel runner -> goal and separation bands"),
    ("10_box_options_and_finishing", "runners vs standing players; pressure after the reception"),
    ("11_priority_check", "priority check PC1-PC12 (inconclusive, kept for the record)"),
    ("16_free_runners", "free runners a second before the cross (FR1-FR9) and the review table"),
    ("17_danger_before", "danger a second before the cross (DS1-DS8, exploratory) and the review table"),
    ("18_counter_check", "are the unmarked runners just counter-attacks? (post-hoc check)"),
    ("19_pose_look", "body pose: did the defender see the runner? (case study, 2 matches; downloads 1.2 GB once)"),
    ("12_figure_three_steps", "README figure 1"),
    ("14_cross_cards", "README figure 2"),
]


def data_ready() -> bool:
    matches = ROOT / "data" / "raw" / "matches"
    return (ROOT / "data" / "raw" / "matches.json").exists() and len(list(matches.glob("*/*_tracking_extrapolated.jsonl"))) >= 20


def main() -> int:
    os.chdir(ROOT)
    sys.stdout.reconfigure(line_buffering=True)  # keep our lines in order with the steps' output
    start = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else STEPS[0][0][:2]
    first = next((i for i, (name, _) in enumerate(STEPS) if name.startswith(start)), None)
    if first is None:
        print(f"no step starts with {start!r}: choose one of {[n[:2] for n, _ in STEPS]}")
        return 2
    env = os.environ | {"PYTHONPATH": str(ROOT), "MPLBACKEND": "Agg"}
    if not data_ready():
        print("Downloading the SkillCorner open data (about 2 GB)...")
        subprocess.run([sys.executable, "src/data/download_data.py", "--all"], env=env, check=True)
    logs = ROOT / "data" / "processed" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)
    t_all = time.time()
    for name, what in STEPS[first:]:
        if name == "07_confirmation" and (ROOT / "data" / "processed" / "confirmation_output.txt").exists():
            print(f"[skip] {name}: already run once (data/processed/confirmation_output.txt)")
            continue
        t0 = time.time()
        log = logs / f"{name}.log"
        with open(log, "w", encoding="utf-8") as fh:
            r = subprocess.run([sys.executable, f"notebooks/{name}.py"], env=env, stdout=fh, stderr=subprocess.STDOUT)
        print(f"[{'ok' if r.returncode == 0 else 'FAILED'}] {name} ({time.time() - t0:.0f} s): {what}")
        if r.returncode:
            print("".join(log.read_text(encoding="utf-8").splitlines(keepends=True)[-20:]))
            return r.returncode
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], env=env)
    print(f"done in {time.time() - t_all:.0f} s: logs in data/processed/logs/, tables in data/processed/, figures in figures/")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
