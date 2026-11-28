"""Central settings. Edit values here; every module reads from this file."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Project root (the folder containing this file)
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Where .mp4 files are read from (searched recursively)
INPUT_DIR = BASE_DIR / "input"
# Where versioned results are written
OUTPUT_DIR = BASE_DIR / "output"

# AssemblyAI key, read from .env ("" if missing; check_setup.py reports it)
ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY", "").strip()
# AssemblyAI language_code of the speech
SOURCE_LANGUAGE = "ko"
# Max characters per Korean caption in the exported SRT
CHARS_PER_CAPTION = 32
# Copy .ko.srt from the latest earlier version instead of paying AssemblyAI again
REUSE_TRANSCRIPTS = True

# Model passed to `claude -p --model`
CLAUDE_MODEL = "sonnet"
# Subtitle entries per `claude -p` call
TRANSLATE_CHUNK_SIZE = 150
# Previously translated lines sent as context
TRANSLATE_CONTEXT_LINES = 3
# Retries per chunk when the reply fails validation
TRANSLATE_RETRIES = 2
# Timeout per `claude -p` call, in seconds
CLAUDE_TIMEOUT_SECONDS = 600
# Fixed translations added to the prompt, e.g. {"화성": "harmony", "코드": "chord"}
GLOSSARY = {}
# One-line topic description for the translator
VIDEO_CONTEXT = "Korean lessons on music theory and guitar."

# "soft" (toggleable track, no re-encode) or "burn" (drawn into the video)
SUBTITLE_MODE = "soft"
# x264 quality for burn mode (lower = better, bigger)
BURN_CRF = 20
# x264 preset for burn mode
BURN_PRESET = "veryfast"
# Keep the extracted audio file after transcription
KEEP_AUDIO = False
