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

# Model passed to `claude -p --model` ("opus" = most accurate; "sonnet" uses less of the Pro limit)
CLAUDE_MODEL = "opus"
# Subtitle entries per `claude -p` call
TRANSLATE_CHUNK_SIZE = 150
# Previously translated lines sent as context
TRANSLATE_CONTEXT_LINES = 20
# Send the whole Korean transcript with every call, so each chunk knows the full lesson
SEND_FULL_TRANSCRIPT = True
# Second pass: Claude reviews the draft against the Korean and fixes errors (about 2x Pro usage)
REFINE_PASS = True
# Retries per chunk when the reply fails validation
TRANSLATE_RETRIES = 2
# Timeout per `claude -p` call, in seconds
CLAUDE_TIMEOUT_SECONDS = 600
# Fixed translations added to the prompt (Korean as spoken/transcribed -> English)
GLOSSARY = {
    "화성": "harmony",
    "코드": "chord",
    "다이어토닉": "diatonic",
    "도미넌트 세븐": "dominant 7th",
    "세컨더리 도미넌트 세븐": "secondary dominant 7th",
    "서스포": "sus4",
    "나인 서스포": "9sus4",
    "플랫 나인": "flat 9",
    "텐션": "tension",
    "비화성음": "non-chord tone",
    "해결": "resolution",
    "보이싱": "voicing",
    "근음": "root",
    "삼음": "the 3rd",
    "사음": "the 4th",
    "원형": "basic form (of the chord)",
    "짧은 세븐": "minor 7th (b7)",
    "긴 세븐": "major 7th",
    "옥타브": "octave",
}
# Description of the videos for the translator (multi-line is fine)
VIDEO_CONTEXT = """Korean piano lessons on jazz/pop harmony (secondary dominants, sus4, flat 9, tensions, voicings).
The teacher speaks casually while demonstrating at the keyboard and pointing at pages of a textbook.
- Phrases like "like this" / "this one" / "here" refer to what is being played or shown. Keep them; never invent notes or chords.
- Bare numbers are scale degrees or intervals: "4가 3이 될 때" = "when the 4th resolves to the 3rd";
  "8이 7이 되면서" = "as the octave (root) drops to the b7". Do not write "4 becomes 3".
- Write chord names in standard notation: C7, C7sus4, A7(b9), Eb7sus4, 9sus4.
- The Korean comes from automatic speech recognition and has errors. Known variants: 서스퍼/사스포 = sus4,
  플랫나잉/플랫 나잉 = flat 9, 세컨다리 = secondary, 고페이지 = that page. If a phrase makes no musical sense
  (e.g. 푸른 라인), translate the term the teacher most likely meant from context, not the literal words.
- Fillers (자, 그렇죠, 알겠죠, 요거) -> "Okay", "Right?", "Got it?", "this", or drop them. Keep a friendly spoken tone."""

# "soft" (toggleable track, no re-encode) or "burn" (drawn into the video)
SUBTITLE_MODE = "soft"
# x264 quality for burn mode (lower = better, bigger)
BURN_CRF = 20
# x264 preset for burn mode
BURN_PRESET = "veryfast"
# Keep the extracted audio file after transcription
KEEP_AUDIO = False
