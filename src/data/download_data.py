"""
Automated downloader for SkillCorner Open Data (PySport Analytics Cup 2.0).
Uses `requests` (certifi SSL) and automatically resolves Git LFS tracking files.
"""
import argparse
import json
from pathlib import Path
import requests
from tqdm import tqdm

RAW_BASE_URL = "https://raw.githubusercontent.com/SkillCorner/opendata/master"
LFS_BASE_URL = "https://media.githubusercontent.com/media/SkillCorner/opendata/master"
DATA_DIR = Path("data/raw")


def fetch_file(rel_path: str, dest_path: Path) -> bool:
    """Downloads a file from GitHub, falling back to Git LFS media URL if needed."""
    if dest_path.exists() and dest_path.stat().st_size > 500:
        print(f"  [✓] Already exists: {dest_path.name}")
        return True

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"{RAW_BASE_URL}/{rel_path}"

    response = requests.get(url, stream=True, timeout=60)
    if response.status_code == 404:
        print(f"  [!] Not found (404): {rel_path}")
        return False
    response.raise_for_status()

    # Write initial download
    with open(dest_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    # Check if the downloaded file is actually a Git LFS pointer (< 250 bytes)
    if dest_path.stat().st_size < 250:
        header = dest_path.read_text(errors="ignore")
        if header.startswith("version https://git-lfs.github.com/spec/v1"):
            lfs_url = f"{LFS_BASE_URL}/{rel_path}"
            print(f"  [↓] Fetching large Git LFS file: {dest_path.name} ...")
            with requests.get(lfs_url, stream=True, timeout=120) as r_lfs:
                r_lfs.raise_for_status()
                total_size = int(r_lfs.headers.get("content-length", 0))
                with open(dest_path, "wb") as f, tqdm(
                    total=total_size, unit="B", unit_scale=True, desc=dest_path.name, leave=False
                ) as pbar:
                    for chunk in r_lfs.iter_content(chunk_size=65536):
                        f.write(chunk)
                        pbar.update(len(chunk))

    print(f"  [✓] Downloaded: {dest_path.name}")
    return True


def download_aggregates():
    """Downloads the season-level A-League aggregate CSV files via GitHub API."""
    print("\n--- 1. Fetching Season Aggregates (175 games) ---")
    api_url = "https://api.github.com/repos/SkillCorner/opendata/contents/data/aggregates"
    resp = requests.get(api_url, timeout=30)
    if resp.status_code == 200:
        for item in resp.json():
            if item["name"].endswith(".csv"):
                rel_path = f"data/aggregates/{item['name']}"
                fetch_file(rel_path, DATA_DIR / "aggregates" / item["name"])
    else:
        print("  [!] Could not list aggregates directory via GitHub API.")


def download_matches(download_all: bool = False, target_match_id: int = 1925299):
    """Downloads match metadata, tracking, dynamic events, and phases of play."""
    print("\n--- 2. Fetching Matches Metadata ---")
    matches_path = DATA_DIR / "matches.json"
    fetch_file("data/matches.json", matches_path)

    with open(matches_path, "r", encoding="utf-8") as f:
        matches_list = json.load(f)

    all_match_ids = [m["id"] for m in matches_list]
    print(f"Found {len(all_match_ids)} matches in matches.json: {all_match_ids}")

    selected_ids = all_match_ids if download_all else [target_match_id]

    for m_id in selected_ids:
        print(f"\n--- Fetching Match {m_id} ---")
        match_folder = DATA_DIR / "matches" / str(m_id)
        files = [
            f"{m_id}_match.json",
            f"{m_id}_tracking_extrapolated.jsonl",
            f"{m_id}_dynamic_events.csv",
            f"{m_id}_phases_of_play.csv",
        ]
        for fname in files:
            rel_path = f"data/matches/{m_id}/{fname}"
            fetch_file(rel_path, match_folder / fname)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download SkillCorner Open Data")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Download all matches in matches.json instead of just one sample match.",
    )
    parser.add_argument(
        "--match-id",
        type=int,
        default=1925299,
        help="Specific match ID to download when --all is not set (default: 1925299).",
    )
    args = parser.parse_args()

    download_aggregates()
    download_matches(download_all=args.all, target_match_id=args.match_id)
    print("\n[Done] Data pipeline ready.")