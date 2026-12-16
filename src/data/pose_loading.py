"""SkillCorner open body pose (29 joints per player, 25 fps), see reference_docs/bodypose_README.md.

Two of our matches have pose (1925299, 1996435). The files are about 600 MB zipped (3.3 GB of JSON) each, so they are
streamed: only the frames asked for are parsed.
"""
import json
import re
import zipfile
from collections.abc import Iterable
from pathlib import Path

import requests
from tqdm import tqdm

POSE_MATCHES = (1925299, 1996435)
POSE_FPS = 25
POSE_PER_TRACKING = 2.5  # pose_frame = 2.5 * tracking_frame (SkillCorner's pose README)
BASE_URL = "https://huggingface.co/datasets/SkillCorner/opendata-bodypose/resolve/main/raw"
POSE_DIR = Path("data/raw/bodypose")
_FRAME = re.compile(rb'^\{"frame":\s*(\d+)')


def download_pose(match_id: int, dest_dir: Path = POSE_DIR) -> Path:
    """Download one match's pose archive once (written to .part, then renamed); returns its path."""
    dest = Path(dest_dir) / f"{match_id}.jsonl.zip"
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".zip.part")
    with requests.get(f"{BASE_URL}/{match_id}.jsonl.zip", stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        with open(part, "wb") as fh, tqdm(total=total, unit="B", unit_scale=True, desc=dest.name) as bar:
            for chunk in r.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
                bar.update(len(chunk))
    if total and part.stat().st_size != total:
        raise OSError(f"{dest.name}: got {part.stat().st_size} bytes, expected {total}")
    with zipfile.ZipFile(part) as zf:  # the archive opens and holds the match file
        if f"{match_id}.jsonl" not in zf.namelist():
            raise OSError(f"{dest.name}: {match_id}.jsonl not in the archive")
    part.rename(dest)
    return dest


def pose_frames(path: Path, wanted: Iterable[int]) -> dict[int, dict]:
    """Stream a pose archive and return {pose frame: record} for the wanted frames only."""
    wanted = set(int(f) for f in wanted)
    out: dict[int, dict] = {}
    if not wanted:
        return out
    last = max(wanted)
    with zipfile.ZipFile(path) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".jsonl"))
        with zf.open(name) as fh:
            for line in fh:
                m = _FRAME.match(line)
                if m is None:
                    continue
                f = int(m.group(1))
                if f in wanted:
                    out[f] = json.loads(line)
                if f > last and len(out) == len(wanted):
                    break
    return out


def pose_frame(tracking_frame: float) -> int:
    """Pose frame at a tracking frame (rounded to the nearest pose frame)."""
    return int(round(tracking_frame * POSE_PER_TRACKING))
