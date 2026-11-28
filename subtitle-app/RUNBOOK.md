# RUNBOOK: Korean → English subtitle pipeline

All commands are run from the `subtitle-app/` folder (the folder containing `main.py`) with the virtual environment activated.

## 1. What this tool does

For every `.mp4` file under `input/` (any folder depth), the tool extracts the audio with ffmpeg, transcribes the Korean speech to a Korean SRT with AssemblyAI, translates that SRT to English with Claude (`claude -p`, using the runner's Claude Pro login), and writes a copy of the video with English subtitles. Each run writes into a new version folder named after the run's start time, mirroring the input tree. Earlier versions and `input/` are never changed.

```
input/
├── harmony-basics/ep01.mp4
└── advanced/chords/ep01.mp4

output/
├── 20261128-153045/                       # first run
│   ├── run.log
│   ├── harmony-basics/ep01.mp4            # video with English subs
│   ├── harmony-basics/ep01.ko.srt         # Korean transcript
│   ├── harmony-basics/ep01.en.srt         # English translation (final)
│   ├── harmony-basics/ep01.en.draft.srt   # first-pass translation, before review
│   ├── advanced/chords/ep01.mp4
│   ├── advanced/chords/ep01.ko.srt
│   └── advanced/chords/ep01.en.srt
└── 20261129-101500/                       # second run (.ko.srt reused from the first)
    └── ... same layout ...
```

## 2. Requirements

- **Python 3.10 or newer**, with the packages from `requirements.txt` (`assemblyai`, `srt`, `python-dotenv`) installed in `.venv`.
- **ffmpeg and ffprobe** on `PATH`. ffmpeg must have the `libmp3lame` encoder. The `subtitles` filter (libass) is only needed for `--mode burn`.
- **Claude Code CLI** (`claude`) on `PATH`, logged in once with the runner's Claude **Pro** account.
- **`ANTHROPIC_API_KEY` should not be set.** The tool removes it before calling `claude -p` anyway, so translation always uses the Pro login, but other tools in the same shell would bill the API.
- **`.env`** containing a non-empty `ASSEMBLYAI_API_KEY`.
- **Videos** in `input/`, each with an audio track.
- **Free disk space** of at least 2 × the total size of the input videos.

`python check_setup.py` checks all of the above offline. `python check_setup.py --online` also verifies the AssemblyAI key (one free API call) and the Claude login (one tiny prompt, uses a little Pro usage).

**Costs**
- AssemblyAI: about **$0.15 per audio hour** (Universal-2, which AssemblyAI uses for Korean). Check current prices at https://www.assemblyai.com/pricing. Transcripts are reused on later runs, so each episode is paid for once.
- Claude translation: uses the runner's **Claude Pro plan limits**, no extra charge. The defaults favour accuracy: `CLAUDE_MODEL = "opus"`, the whole Korean transcript is sent with every call, and a second review pass (`REFINE_PASS`) roughly doubles usage. A long episode can use a large part of the 5-hour usage window; when the limit is hit the run stops and can be resumed. To use less, set `CLAUDE_MODEL = "sonnet"` and/or `REFINE_PASS = False` in `config.py`.

## 3. First-time setup

### Windows (PowerShell)

```powershell
# 1. Install ffmpeg (skip if `ffmpeg -version` already works), then open a NEW terminal
winget install Gyan.FFmpeg
# 2. Create and activate the virtual environment
cd subtitle-app
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# (if activation is blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned)
# 3. Install packages
pip install -r requirements.txt
# 4. Create .env, then open it and paste your AssemblyAI key after ASSEMBLYAI_API_KEY=
Copy-Item .env.example .env
notepad .env
# 5. Log in to Claude once (choose the Pro account), then type /exit
claude
# 6. Check everything
python check_setup.py --online
```

### macOS / Linux (bash)

```bash
# 1. Install ffmpeg (skip if `ffmpeg -version` already works)
brew install ffmpeg            # macOS
sudo apt install ffmpeg        # Debian/Ubuntu
# 2. Create and activate the virtual environment
cd subtitle-app
python3 -m venv .venv
source .venv/bin/activate
# 3. Install packages
pip install -r requirements.txt
# 4. Create .env, then paste your AssemblyAI key after ASSEMBLYAI_API_KEY=
cp .env.example .env
nano .env
# 5. Log in to Claude once (choose the Pro account), then type /exit
claude
# 6. Check everything
python check_setup.py --online
```

Expected result of step 6: every line starts with `[OK]` (a `[WARN]` about the subtitles filter is fine if you only use soft mode). The exit code is 0.

## 4. How to run

Put the `.mp4` files in `input/` (subfolders are fine), then:

| Command | When to use it |
|---|---|
| `python main.py --dry-run` | See what would be done. No API calls, no files written. |
| `python main.py --only harmony-basics/ep01.mp4` | **First time: test one file** (path relative to `input/`, forward slashes). |
| `python main.py` | Process every video into a new version folder. |
| `python main.py --resume 20261128-153045` | Continue a run that stopped (usage limit, Ctrl+C, error). Skips finished steps. |
| `python main.py --mode burn` | Burn subtitles into the picture for this run (slow, re-encodes). Combine with the others. |

The exit code is 0 when every file succeeded, otherwise 1. The last lines printed are a summary with each failed file and the resume command.

## 5. How it works

| Module | Job |
|---|---|
| `config.py` | All settings (paths, model, chunk size, glossary, subtitle mode...). Edit values here. |
| `paths.py` | Finds input videos, builds the mirrored output paths, creates version IDs, finds reusable transcripts. |
| `audio.py` | `ffmpeg` → mono 16 kHz MP3 (small upload), and `has_audio_stream` (ffprobe). |
| `transcribe.py` | Uploads the audio to AssemblyAI (`language_code="ko"`), writes `.ko.srt`. Logs the transcript ID. No automatic retries. |
| `translate.py` | Parses the SRT and sends only `[index] text` lines to `claude -p`, in chunks of `TRANSLATE_CHUNK_SIZE`. Each call also gets `VIDEO_CONTEXT`, `GLOSSARY`, the episode path (e.g. `advanced/chords/ep01`), the whole Korean transcript (`SEND_FULL_TRANSCRIPT`) and the last `TRANSLATE_CONTEXT_LINES` English lines. **Pass 1** translates and saves `.en.draft.srt`. **Pass 2** (`REFINE_PASS`) sends Korean + draft side by side and asks Claude to fix mistranslations, music-theory errors and inconsistent terms. Every reply is checked (every index back, none extra or empty) and retried up to `TRANSLATE_RETRIES` times. The SRT is rebuilt with the **original timestamps**, via a temp file, so a half-done `.en.srt` never exists. |
| `mux.py` | Writes the output MP4 via a `.tmp.mp4` file, then renames it. |
| `main.py` | Runs the steps for each video, one at a time; logs everything. |
| `check_setup.py` | Checks requirements. |

**Per video**, each step is skipped if its output file already exists:
1. **Transcript** (`.ko.srt`): copied from the newest earlier version that has one (log says `transcript reused from ...`), unless `REUSE_TRANSCRIPTS = False`; otherwise audio extraction + AssemblyAI. The audio file is deleted afterwards unless `KEEP_AUDIO = True`.
2. **Translation** (`.en.srt`). If `.en.draft.srt` exists (the run stopped during the review pass), pass 1 is skipped. Compare the draft with `.en.srt` to see what the review changed.
3. **Mux** (`.mp4`).

**Versioning:** each run creates `output/<YYYYMMDD-HHMMSS>/` once at startup. Nothing in earlier versions or `input/` is modified. To redo something, start a new run (transcripts are still reused). To redo a transcript too, set `REUSE_TRANSCRIPTS = False` in `config.py` for that run.

**Resume:** `--resume <version>` works inside an existing version folder and skips steps whose output exists.

**Subtitle modes:**
- `soft` (default): adds a toggleable `mov_text` English track. No re-encode, fast, same file size.
- `burn`: draws the subtitles into the frames with libx264 (`BURN_CRF`, `BURN_PRESET`). Always visible everywhere, but slow.

**Logs:** everything printed is also appended to `output/<version>/run.log`.

## 6. Troubleshooting

**ffmpeg / ffprobe not found**
- Symptom: `[FAIL] ffmpeg not found on PATH`, or in `run.log`: `FileNotFoundError: [WinError 2] The system cannot find the file specified`.
- Cause: ffmpeg isn't installed, or the terminal was opened before installing it.
- Fix: Windows `winget install Gyan.FFmpeg`, macOS `brew install ffmpeg`, Linux `sudo apt install ffmpeg`. Open a new terminal and check `ffmpeg -version`.

**`claude` not found, or not logged in**
- Symptom: `[FAIL] claude CLI not found`, or `ClaudeError: claude -p failed (exit 1): ...` mentioning login/authentication.
- Cause: Claude Code isn't installed, or isn't logged in.
- Fix: install Claude Code (https://claude.com/claude-code), run `claude`, log in with the Pro account, type `/exit`, then `python check_setup.py --online`.

**Claude usage limit reached**
- Symptom: `Claude usage limit reached. Wait for the limit to reset, then run: python main.py --resume <version>`.
- Cause: the Pro plan usage window is used up.
- Fix: wait until the limit resets (the time is shown in the Claude app or by running `claude`), then run the printed `python main.py --resume <version>` command.

**Translation billed to the API / unexpected API charges**
- Cause: `ANTHROPIC_API_KEY` is set somewhere and another Claude tool used it. (This tool removes it for `claude -p`.)
- Check: Windows `echo $env:ANTHROPIC_API_KEY`; macOS/Linux `echo $ANTHROPIC_API_KEY`.
- Fix: Windows: `Remove-Item Env:ANTHROPIC_API_KEY` (current shell) and `[Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", $null, "User")` (permanently). macOS/Linux: `unset ANTHROPIC_API_KEY` and remove the `export ANTHROPIC_API_KEY=...` line from `~/.bashrc`, `~/.zshrc` or `~/.profile`.

**`ASSEMBLYAI_API_KEY is not set` / invalid key (401)**
- Symptom: `ASSEMBLYAI_API_KEY is not set - copy .env.example to .env`, or `AssemblyAI request failed ... (is ASSEMBLYAI_API_KEY valid?): Failed to upload audio file: Invalid API key`.
- Fix: copy `.env.example` to `.env` (see setup step 4) and paste the key from https://www.assemblyai.com/app with no quotes or spaces. Check with `python check_setup.py --online`.

**AssemblyAI transcript error, or "no speech detected"**
- Symptom: `AssemblyAI failed for ...: <error>` or `No speech detected in ... (the episode may be music only)`.
- Cause: music-only video, speech not in Korean, silent or very quiet audio, or a temporary AssemblyAI problem.
- Fix: play the file and check it has Korean speech. For a temporary error, run `python main.py --resume <version>`. Give AssemblyAI support the transcript ID from `run.log`.

**`TranslationError` (missing indices)**
- Symptom: `TranslationError: bad reply after retries: missing=[...] extra=[...]`.
- Cause: Claude merged, split or dropped lines in a large chunk.
- Fix: lower `TRANSLATE_CHUNK_SIZE` in `config.py` (for example to `60`), then `python main.py --resume <version>`.

**English output has extra text, or Korean left in it**
- Cause: the model added a note on a line, or left a term untranslated.
- Fix: add the terms to `GLOSSARY` in `config.py` and/or make `VIDEO_CONTEXT` more specific. Start a **new** run (`python main.py`): transcripts are reused, translations are redone. Lowering `TRANSLATE_CHUNK_SIZE` also helps.

**`UnicodeDecodeError` / garbled Korean on Windows**
- Cause: the console or Python isn't using UTF-8.
- Fix: in PowerShell run `chcp 65001` and `$env:PYTHONUTF8 = "1"` before `python main.py`. All files are written as UTF-8; open the `.srt` files in an editor that uses UTF-8.

**Burn mode: `Unable to open ...` / subtitles filter errors**
- Cause: the ffmpeg build has no libass (`No such filter: 'subtitles'`), or a path problem.
- Fix: run `python check_setup.py`. If it warns about the subtitles filter, install a full ffmpeg build (Windows: `winget install Gyan.FFmpeg`). The tool already runs ffmpeg in the subtitle's folder and passes only the file name, so paths with spaces, drive letters or Korean characters are handled.

**Subtitles don't show in the player (soft mode)**
- Cause: the player hides subtitle tracks by default, or doesn't support `mov_text` (many browsers and upload sites).
- Fix: turn on the "English" subtitle track in the player (VLC: Subtitle → Sub Track). For browsers/sites, start a new run with `python main.py --mode burn`.

**Video has no audio stream**
- Symptom: `[WARN] no audio stream in: ...`, or `ffmpeg produced no audio for ...: the video may have no audio track`.
- Fix: there's nothing to transcribe. Remove the file from `input/` or replace it with a version that has audio.

**Disk full**
- Symptom: ffmpeg errors containing `No space left on device`, or `[WARN] only X GB free`.
- Fix: free up space (old `output/<version>/` folders you no longer need can be removed **by the user**), then `python main.py --resume <version>`.

**A run was interrupted (Ctrl+C, crash, closed terminal)**
- Fix: find the newest folder in `output/` and run `python main.py --resume <that folder name>`. Finished files are skipped.

**What to send when asking for help**
- The last 50 lines of the log: Windows `Get-Content output\<version>\run.log -Tail 50`; macOS/Linux `tail -n 50 output/<version>/run.log`.
- The output of `python check_setup.py`.
- The operating system and version.
- Never send the contents of `.env`.

## 7. Instructions for AI agents helping a user

1. Always run `python check_setup.py` first, and fix every `[FAIL]` before anything else.
2. Never delete or edit files in `input/` or in existing `output/<version>/` folders. To redo work, start a new run.
3. Never set `ANTHROPIC_API_KEY` for this tool.
4. Never print, paste or commit the contents of `.env`.
5. Test with `python main.py --only <one file>` before a full run.
6. When a run stops partway, use `python main.py --resume <version>` instead of starting over. This saves Pro usage and AssemblyAI cost.
7. Read `output/<version>/run.log` to diagnose before suggesting fixes.
