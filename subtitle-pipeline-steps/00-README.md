# Korean → English subtitle pipeline — implementation steps

These files are instructions for a coding agent (for example Claude Code). Implement them **in order, one step at a time**. Finish each step's "Acceptance check" before you start the next step.

## What we are building

A small Python command-line tool. For every `.mp4` under an input folder, it:

1. extracts the audio (ffmpeg)
2. transcribes the Korean speech to a Korean SRT (AssemblyAI API)
3. translates the SRT to English (Claude, through the `claude -p` CLI, using the user's Claude Pro login)
4. writes an MP4 with the English subtitles (ffmpeg): a soft subtitle track by default, or burned in

## Fixed design decisions (do not change without asking the user)

- **Language:** Python 3.10+. The user wants the **simplest** solution: plain functions, no classes unless needed, no frameworks, no database, no async.
- **Modules:** `config.py`, `paths.py`, `audio.py`, `transcribe.py`, `translate.py`, `mux.py`, `main.py`, and `check_setup.py` (step 08).
- **Input:** recursively read all `*.mp4` files under `input/` (any folder depth). Ignore other files.
- **Output versioning:** each run creates one version folder named after the run start time, to the second: `output/<YYYYMMDD-HHMMSS>/`. Inside that folder, mirror the input tree exactly:
  ```
  input/harmony-basics/ep01.mp4
  → output/20261128-153045/harmony-basics/ep01.mp4      (video with English subs)
  → output/20261128-153045/harmony-basics/ep01.ko.srt   (Korean transcript)
  → output/20261128-153045/harmony-basics/ep01.en.srt   (English translation)
  ```
  - Create the version ID **once** at startup. Every file in that run uses the same version folder.
  - Never modify or delete earlier version folders, or anything in `input/`.
- **Resume:** `python main.py --resume <version>` continues inside an existing version folder and skips any step whose output file already exists. This is for runs that stopped partway, for example when the Claude Pro usage limit was hit.
- **Reuse transcripts:** on a new run, if a `.ko.srt` for the same relative path exists in the most recent earlier version, copy it instead of calling AssemblyAI again. This avoids paying twice. It can be turned off in config.
- **Subtitle mode:** `soft` (default; a toggleable `mov_text` track, no re-encode) or `burn` (drawn into the video, re-encoded).
- **Translation billing:** `claude -p` must use the user's **Pro login**. When calling it, remove `ANTHROPIC_API_KEY` from the subprocess environment so the user isn't billed at API rates by accident.

## Steps

| Step | File | Produces |
|---|---|---|
| 01 | `01-project-setup-and-config.md` | folders, `requirements.txt`, `.env.example`, `config.py` |
| 02 | `02-paths-and-versioning.md` | `paths.py` |
| 03 | `03-audio.md` | `audio.py` |
| 04 | `04-transcribe.md` | `transcribe.py` |
| 05 | `05-translate.md` | `translate.py` |
| 06 | `06-mux.md` | `mux.py` |
| 07 | `07-main-pipeline.md` | `main.py` |
| 08 | `08-documentation.md` | `check_setup.py`, `RUNBOOK.md`, `CLAUDE.md` |

## Rules for the implementing agent

- Before you use a library or API, check its **current** documentation (AssemblyAI Python SDK, ffmpeg options, `claude` CLI flags). These instructions describe intent; if an exact name has changed, follow the current docs and add a short comment saying so.
- Use UTF-8 everywhere (`encoding="utf-8"` on every file open). Korean text must survive on Windows.
- Use `pathlib.Path` for all paths, and never build paths with string concatenation. The tool must work on Windows, macOS and Linux.
- Call external tools with `subprocess.run([...], check=False)` using a list of arguments, never `shell=True`. Check the return code yourself and raise a clear error that includes the tool's stderr.
- For testing, make a short sample clip instead of using full episodes:
  `ffmpeg -i input/<some>.mp4 -t 60 -c copy input/_sample/sample.mp4`
  (Delete `input/_sample/` when finished.)
- Keep each module small. If a module grows past ~150 lines, simplify it.
