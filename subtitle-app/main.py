"""Run the pipeline: python main.py [--resume VERSION] [--mode soft|burn] [--only REL] [--dry-run]"""
import argparse
import shutil
import sys
from pathlib import Path

import config
import paths
from audio import extract_audio
from mux import mux
from transcribe import transcribe_to_srt
from translate import UsageLimitError, translate_srt

LOG_FILE: Path | None = None


def log(msg: str = "") -> None:
    print(msg, flush=True)
    if LOG_FILE:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(msg + "\n")


def process_video(video: Path, out: dict[str, Path], version_id: str, mode: str, tag: str, dry: bool) -> bool:
    """Run the missing steps for one video. Returns True if anything was done."""
    did = False
    if out["ko_srt"].exists():
        log(f"{tag} transcript exists, skipping")
    elif config.REUSE_TRANSCRIPTS and (old := paths.find_reusable_transcript(
            video, config.INPUT_DIR, config.OUTPUT_DIR, version_id)):
        log(f"{tag} transcript reused from {old.relative_to(config.OUTPUT_DIR)}")
        if not dry:
            shutil.copy2(old, out["ko_srt"])
        did = True
    else:
        log(f"{tag} extracting audio + transcribing (AssemblyAI)...")
        if not dry:
            extract_audio(video, out["audio"])
            transcribe_to_srt(out["audio"], out["ko_srt"])
            if not config.KEEP_AUDIO:
                out["audio"].unlink(missing_ok=True)
        did = True

    if out["en_srt"].exists():
        log(f"{tag} translation exists, skipping")
    else:
        log(f"{tag} translating...")
        if not dry:
            translate_srt(out["ko_srt"], out["en_srt"], video.relative_to(config.INPUT_DIR).with_suffix("").as_posix())
        did = True

    if out["mp4"].exists():
        log(f"{tag} video exists, skipping")
    else:
        log(f"{tag} muxing subtitles ({mode})...")
        if not dry:
            mux(video, out["en_srt"], out["mp4"], mode)
        did = True
    return did


def main() -> int:
    global LOG_FILE
    sys.stdout.reconfigure(errors="replace")  # Korean paths must not crash a non-UTF-8 console
    ap = argparse.ArgumentParser(description="Korean -> English subtitle pipeline")
    ap.add_argument("--resume", metavar="VERSION", help="continue inside output/VERSION")
    ap.add_argument("--mode", choices=["soft", "burn"], default=config.SUBTITLE_MODE)
    ap.add_argument("--only", metavar="REL_PATH", help="process one file, relative to input/")
    ap.add_argument("--dry-run", action="store_true", help="show what would be done; no API calls")
    args = ap.parse_args()

    if args.resume:
        version_id = args.resume
        if not (config.OUTPUT_DIR / version_id).is_dir():
            print(f"Version folder not found: {config.OUTPUT_DIR / version_id}")
            return 1
    else:
        version_id = paths.new_version_id()
    version_dir = config.OUTPUT_DIR / version_id
    resume_cmd = f"python main.py --resume {version_id}"

    videos = paths.find_videos(config.INPUT_DIR)
    if args.only:
        wanted = (config.INPUT_DIR / args.only).resolve()
        videos = [v for v in videos if v.resolve() == wanted]
    if not videos:
        print(f"No .mp4 files found. Put videos (any folder depth) in: {config.INPUT_DIR}"
              + (f" (--only {args.only} matched nothing)" if args.only else ""))
        return 1

    if not args.dry_run:
        version_dir.mkdir(parents=True, exist_ok=True)
        LOG_FILE = version_dir / "run.log"
    log(f"=== {'DRY RUN ' if args.dry_run else ''}version {version_dir}")
    log(f"videos: {len(videos)} | subtitle mode: {args.mode} | Claude model: {config.CLAUDE_MODEL}")

    done, skipped, failed = 0, 0, []
    for n, video in enumerate(videos, 1):
        rel = video.relative_to(config.INPUT_DIR).as_posix()
        tag = f"[{n}/{len(videos)}] {rel} -"
        try:
            out = paths.output_paths(video, config.INPUT_DIR, version_dir, mkdir=not args.dry_run)
            if process_video(video, out, version_id, args.mode, tag, args.dry_run):
                done += 1
            else:
                skipped += 1
        except UsageLimitError as e:
            log(f"{tag} {e}")
            log(f"Claude usage limit reached. Wait for the limit to reset, then run: {resume_cmd}")
            return 1
        except KeyboardInterrupt:
            log(f"\nInterrupted. To continue, run: {resume_cmd}")
            return 1
        except Exception as e:
            log(f"{tag} FAILED: {type(e).__name__}: {e}")
            failed.append((rel, f"{type(e).__name__}: {str(e)[:300]}"))

    log(f"\n=== summary: {done} done, {skipped} skipped, {len(failed)} failed")
    for rel, err in failed:
        log(f"  FAILED {rel}: {err}")
    log(f"output: {version_dir}")
    if failed:
        log(f"fix the problem, then run: {resume_cmd}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
