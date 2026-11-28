# Step 08 — Agent-facing documentation and setup check

## Goal
Whoever runs this tool will likely ask **their own Claude Code agent** to help. Write docs aimed at that agent: precise, step by step, with exact commands and expected outputs. Then the runner can say "help me run this" and their agent can do it.

## Create these files

### 1. `check_setup.py`: automatic requirements check
Run with `python check_setup.py`. Print one line per check, like `[OK] ...`, `[WARN] ...` or `[FAIL] ... → how to fix`. Exit with code 1 if any check FAILs.

| Check | How | If it fails |
|---|---|---|
| Python ≥ 3.10 | `sys.version_info` | FAIL: install Python 3.10+ |
| Packages installed | try importing `assemblyai`, `srt`, `dotenv` | FAIL: `pip install -r requirements.txt` (inside the venv) |
| ffmpeg on PATH | `shutil.which("ffmpeg")`, then `ffmpeg -version` | FAIL: install instructions for Windows (winget/choco), macOS (brew) and Linux (apt) |
| ffprobe on PATH | same | FAIL: it comes with ffmpeg |
| ffmpeg has libmp3lame and the subtitles filter | `ffmpeg -hide_banner -encoders` contains `libmp3lame`; `ffmpeg -hide_banner -filters` contains `subtitles` | FAIL / WARN (the subtitles filter is only needed for burn mode) |
| Claude CLI on PATH | `shutil.which("claude")` and `claude --version` | FAIL: install Claude Code, then run `claude` once and log in with the Pro account |
| ANTHROPIC_API_KEY not set | `os.environ` | WARN: it is ignored by the tool, but explain why |
| `.env` exists and the key is non-empty | `config.ASSEMBLYAI_API_KEY` | FAIL: copy `.env.example` to `.env` and paste the key |
| AssemblyAI key valid (only with `--online`) | a cheap authenticated request, e.g. listing transcripts with limit 1 (check the current API docs) | FAIL: invalid key |
| Claude login works (only with `--online`) | `claude -p "Reply with exactly: OK"` with `ANTHROPIC_API_KEY` removed from env; expect `OK` in the output | FAIL: run `claude` and log in. This uses a tiny bit of Pro usage. |
| Input has videos | `paths.find_videos(INPUT_DIR)` count > 0 | WARN: put `.mp4` files in `input/` |
| Videos have audio | `audio.has_audio_stream` for each | WARN: list the files with no audio |
| Free disk space | `shutil.disk_usage(OUTPUT_DIR)` ≥ 2 × total input size (soft mode) | WARN |

Without `--online`, the script makes **no** network calls and uses no API credit or Pro usage.

### 2. `RUNBOOK.md`: the main document for agents
Required sections, in this order:

1. **What this tool does.** 3–4 sentences plus the input → output tree example (use the one from step 02, including two version folders).
2. **Requirements.** The table from `check_setup.py`, in prose form, plus costs: AssemblyAI ≈ $0.15 per audio hour (Universal-2, Korean; check the current pricing), and Claude translation uses the runner's Claude Pro plan limits (no extra charge).
3. **First-time setup.** Numbered exact commands for Windows (PowerShell) **and** macOS/Linux (bash): create the venv, activate it, install requirements, create `.env`, log in to Claude, then run `python check_setup.py --online`.
4. **How to run.** All commands from step 07, with when to use each. Recommend that first-time users test with `--only <one file>` before running everything.
5. **How it works.** A short explanation of each module and each step, the versioning rules, resume, transcript reuse, soft vs burn mode, and where the logs are (`output/<version>/run.log`).
6. **Troubleshooting.** One entry for each problem below. Each entry has the **symptom (exact error text where possible)**, the **cause** and the **fix (exact commands)**:
   - `ffmpeg` / `ffprobe` not found
   - `claude` not found, or not logged in
   - Claude usage limit reached → wait, then `--resume <version>`
   - translation billed to API / unexpected API charges → `ANTHROPIC_API_KEY` set elsewhere; how to check and unset it on each OS
   - `ASSEMBLYAI_API_KEY is not set` / invalid key (401)
   - AssemblyAI transcript error, or "no speech detected" (music-only video, wrong language, silent audio)
   - `TranslationError` (missing indices) → lower `TRANSLATE_CHUNK_SIZE`, then resume
   - English output has extra text or Korean left in it
   - `UnicodeDecodeError` / garbled Korean on Windows → UTF-8, `chcp 65001`, `PYTHONUTF8=1`
   - burn mode: `Unable to open` / subtitles filter errors → path escaping, ffmpeg built without libass
   - subtitles don't show in the player (soft mode) → turn on the subtitle track; some browsers/sites ignore `mov_text`, so use `--mode burn`
   - video has no audio stream
   - disk full
   - a run was interrupted → resume
   - "What should I send when asking for help": the last 50 lines of `run.log`, the `check_setup.py` output, and the OS.
7. **Instructions for AI agents helping a user.** A short, explicit list:
   - Always run `python check_setup.py` first and fix FAILs before anything else.
   - Never delete or edit files in `input/` or in existing `output/<version>/` folders. To redo work, start a new run.
   - Never set `ANTHROPIC_API_KEY` for this tool.
   - Don't print or commit the `.env` contents.
   - Test with `--only` before a full run.
   - When a run stops partway, use `--resume <version>` instead of starting over, to save Pro usage and AssemblyAI cost.
   - Read `output/<version>/run.log` to diagnose before suggesting fixes.

### 3. `CLAUDE.md`: auto-loaded by Claude Code in this folder
Keep it short (≤ 15 lines):
- one line saying what the project is,
- "Read RUNBOOK.md before helping the user run or fix this tool.",
- "First step for any help request: `python check_setup.py`.",
- the safety rules from section 7 of the runbook, as bullets.

## Acceptance check
- `python check_setup.py` runs on a machine without `.env`, and shows a FAIL for the key with a clear fix, but no crash.
- After a full setup, `python check_setup.py --online` shows all OK.
- **Fresh-agent test:** open a new Claude Code session in the project folder and ask "Help me run this tool on my videos." The agent should find the runbook through `CLAUDE.md`, run `check_setup.py`, and give correct next steps without reading the source code.
- Every command in `RUNBOOK.md` has been run at least once and works as written.
