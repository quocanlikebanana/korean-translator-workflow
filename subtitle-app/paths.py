"""All path logic: input discovery, output layout, versioning, transcript reuse."""
import re
import time
from datetime import datetime
from pathlib import Path

import config

VERSION_RE = re.compile(r"^\d{8}-\d{6}$")


def new_version_id() -> str:
    """Local time as YYYYMMDD-HHMMSS, unique among existing version folders."""
    while True:
        vid = datetime.now().strftime("%Y%m%d-%H%M%S")
        if not (config.OUTPUT_DIR / vid).exists():
            return vid
        time.sleep(1)


def find_videos(input_dir: Path) -> list[Path]:
    """All *.mp4 (any case) under input_dir, skipping hidden files/folders, sorted by relative path."""
    found = []
    for p in input_dir.rglob("*"):
        rel = p.relative_to(input_dir)
        if p.is_file() and p.suffix.lower() == ".mp4" and not any(part.startswith(".") for part in rel.parts):
            found.append(p)
    return sorted(found, key=lambda p: p.relative_to(input_dir).as_posix())


def output_paths(video: Path, input_dir: Path, version_dir: Path, mkdir: bool = True) -> dict[str, Path]:
    """Mirror the video's relative path under version_dir (mkdir=False for --dry-run)."""
    rel = video.relative_to(input_dir)
    out_dir = version_dir / rel.parent
    if mkdir:
        out_dir.mkdir(parents=True, exist_ok=True)
    return {
        "mp4": out_dir / f"{rel.stem}.mp4",
        "ko_srt": out_dir / f"{rel.stem}.ko.srt",
        "en_srt": out_dir / f"{rel.stem}.en.srt",
        "audio": out_dir / f"{rel.stem}.audio.mp3",
    }


def previous_versions(output_dir: Path, current_id: str) -> list[Path]:
    """Existing version folders that sort before current_id, newest first."""
    if not output_dir.is_dir():
        return []
    return sorted(
        (d for d in output_dir.iterdir() if d.is_dir() and VERSION_RE.match(d.name) and d.name < current_id),
        key=lambda d: d.name,
        reverse=True,
    )


def find_reusable_transcript(video: Path, input_dir: Path, output_dir: Path, current_id: str) -> Path | None:
    """Newest non-empty .ko.srt for the same relative path in an earlier version, or None."""
    rel = video.relative_to(input_dir)
    for version in previous_versions(output_dir, current_id):
        candidate = version / rel.parent / f"{rel.stem}.ko.srt"
        if candidate.is_file() and candidate.stat().st_size > 0:
            return candidate
    return None
