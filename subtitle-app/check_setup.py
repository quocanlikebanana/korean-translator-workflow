"""Check everything the pipeline needs. Usage: python check_setup.py [--online]
Without --online no network calls are made (no API credit or Pro usage)."""
import importlib
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(errors="replace")
ONLINE = "--online" in sys.argv
failed = False


def ok(msg): print(f"[OK] {msg}")
def warn(msg): print(f"[WARN] {msg}")
def fail(msg, fix):
    global failed
    failed = True
    print(f"[FAIL] {msg} -> {fix}")


def run(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              check=False, **kw)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))


if sys.version_info >= (3, 10):
    ok(f"Python {sys.version.split()[0]}")
else:
    fail(f"Python {sys.version.split()[0]} is too old", "install Python 3.10+ from python.org")

missing = []
for mod in ("assemblyai", "srt", "dotenv"):
    try:
        importlib.import_module(mod)
    except ImportError:
        missing.append(mod)
if missing:
    fail(f"missing packages: {', '.join(missing)}", "activate .venv, then: pip install -r requirements.txt")
else:
    ok("Python packages installed")

FFMPEG_FIX = ("Windows: winget install Gyan.FFmpeg (or choco install ffmpeg) | macOS: brew install ffmpeg | "
              "Linux: sudo apt install ffmpeg, then open a new terminal")
for tool in ("ffmpeg", "ffprobe"):
    if shutil.which(tool) and run([tool, "-version"]).returncode == 0:
        ok(f"{tool} found: {shutil.which(tool)}")
    else:
        fail(f"{tool} not found on PATH", FFMPEG_FIX if tool == "ffmpeg" else "ffprobe comes with ffmpeg: " + FFMPEG_FIX)

if shutil.which("ffmpeg"):
    if "libmp3lame" in run(["ffmpeg", "-hide_banner", "-encoders"]).stdout:
        ok("ffmpeg has libmp3lame")
    else:
        fail("ffmpeg lacks the libmp3lame encoder", "install a full ffmpeg build (see the ffmpeg fix above)")
    if " subtitles " in run(["ffmpeg", "-hide_banner", "-filters"]).stdout:
        ok("ffmpeg has the subtitles filter (burn mode)")
    else:
        warn("ffmpeg has no subtitles filter (built without libass): only --mode burn needs it")

claude = shutil.which("claude")
if claude and run([claude, "--version"]).returncode == 0:
    ok(f"claude CLI found: {run([claude, '--version']).stdout.strip()}")
else:
    fail("claude CLI not found", "install Claude Code (https://claude.com/claude-code), run `claude` once and log in with the Pro account")

if os.environ.get("ANTHROPIC_API_KEY"):
    warn("ANTHROPIC_API_KEY is set in your environment. The tool removes it when calling `claude -p` so "
         "translation uses your Pro login, but other Claude tools in this shell may bill the API")
else:
    ok("ANTHROPIC_API_KEY not set (translation uses the Pro login)")

if "dotenv" in missing:
    print("Skipping the remaining checks until packages are installed.")
    sys.exit(1)

import config  # noqa: E402  (needs python-dotenv)
import paths   # noqa: E402

if not (config.BASE_DIR / ".env").is_file():
    fail(".env not found", "copy .env.example to .env and paste your AssemblyAI key")
elif not config.ASSEMBLYAI_API_KEY or config.ASSEMBLYAI_API_KEY == "your-assemblyai-key-here":
    fail("ASSEMBLYAI_API_KEY is empty in .env", "paste your key from https://www.assemblyai.com/app into .env")
else:
    ok("ASSEMBLYAI_API_KEY is set")

if ONLINE and config.ASSEMBLYAI_API_KEY and "assemblyai" not in missing:
    import assemblyai as aai
    aai.settings.api_key = config.ASSEMBLYAI_API_KEY
    try:
        aai.Transcriber().list_transcripts(aai.ListTranscriptParameters(limit=1))
        ok("AssemblyAI key is valid")
    except Exception as e:
        fail(f"AssemblyAI key check failed: {e}", "check the key in .env (https://www.assemblyai.com/app)")

if ONLINE and claude:
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    r = run([claude, "-p", "Reply with exactly: OK"], env=env, timeout=120)
    if r.returncode == 0 and "OK" in r.stdout:
        ok("Claude login works (Pro)")
    else:
        fail(f"claude -p failed: {(r.stderr or r.stdout).strip()[:300]}", "run `claude` and log in with the Pro account")

videos = paths.find_videos(config.INPUT_DIR)
if videos:
    ok(f"{len(videos)} video(s) in {config.INPUT_DIR}")
else:
    warn(f"no .mp4 files in {config.INPUT_DIR}: put your videos there (subfolders are fine)")

if videos and shutil.which("ffprobe"):
    from audio import has_audio_stream
    silent = [v.relative_to(config.INPUT_DIR).as_posix() for v in videos if not has_audio_stream(v)]
    if silent:
        warn(f"no audio stream in: {', '.join(silent)}")
    else:
        ok("all videos have audio")

need = 2 * sum(v.stat().st_size for v in videos)
free = shutil.disk_usage(config.OUTPUT_DIR).free
if free >= need:
    ok(f"free disk space {free / 1e9:.1f} GB (need ~{need / 1e9:.1f} GB)")
else:
    warn(f"only {free / 1e9:.1f} GB free, ~{need / 1e9:.1f} GB recommended: free up space or move videos")

sys.exit(1 if failed else 0)
