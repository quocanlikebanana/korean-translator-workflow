# Step 02 — Input discovery, output paths and versioning (`paths.py`)

## Goal
Put all path logic in one module, so that no other module ever works out where a file goes.

## Functions

```python
def new_version_id() -> str
```
Returns the local time now as `YYYYMMDD-HHMMSS` (for example `20261128-153045`). Don't use colons, because they aren't allowed in Windows folder names. If `OUTPUT_DIR/<id>` already exists (two runs in the same second), wait one second and try again.

```python
def find_videos(input_dir: Path) -> list[Path]
```
Recursively finds `*.mp4` (case-insensitive: `.mp4`, `.MP4`) under `input_dir`, sorted by relative path. Skip hidden folders and files (names starting with `.`).

```python
def output_paths(video: Path, input_dir: Path, version_dir: Path) -> dict[str, Path]
```
Mirrors the video's relative path under `version_dir` and returns:
```python
{
  "mp4":    version_dir / rel.parent / f"{rel.stem}.mp4",
  "ko_srt": version_dir / rel.parent / f"{rel.stem}.ko.srt",
  "en_srt": version_dir / rel.parent / f"{rel.stem}.en.srt",
  "audio":  version_dir / rel.parent / f"{rel.stem}.audio.mp3",
}
```
Create the parent folder if it's missing.

```python
def previous_versions(output_dir: Path, current_id: str) -> list[Path]
```
Returns the existing version folders whose names match `^\d{8}-\d{6}$` and sort before `current_id`, newest first.

```python
def find_reusable_transcript(video: Path, input_dir: Path, output_dir: Path, current_id: str) -> Path | None
```
Goes through `previous_versions(...)`, newest first, and returns the first existing `<version>/<rel.parent>/<rel.stem>.ko.srt` it finds, or `None`. An empty (0-byte) file doesn't count.

## Example (use it as a mental test)

```
input/
├── harmony-basics/ep01.mp4
└── advanced/chords/ep01.mp4
```
Run at 2026-11-28 15:30:45 →
```
output/20261128-153045/harmony-basics/ep01.mp4 | ep01.ko.srt | ep01.en.srt
output/20261128-153045/advanced/chords/ep01.mp4 | ep01.ko.srt | ep01.en.srt
```
The two `ep01` files don't clash, because their folders are mirrored.

## Acceptance check
Write a small throwaway script (don't keep it) that:
- creates a temporary input tree with 2–3 empty `.mp4` files at different depths, plus a `.txt` file,
- asserts that `find_videos` returns only the mp4s, in sorted order,
- asserts that `output_paths` mirrors the tree under a fake version folder,
- creates a fake older version containing one `.ko.srt` and asserts that `find_reusable_transcript` finds it and returns `None` for the other videos.
