"""Audio extraction with ffmpeg."""
import subprocess
from pathlib import Path


def extract_audio(video: Path, audio_out: Path) -> Path:
    """Extract mono 16 kHz 64k MP3 (enough for speech recognition)."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video),
           "-vn", "-ac", "1", "-ar", "16000", "-c:a", "libmp3lame", "-b:a", "64k", str(audio_out)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg audio extraction failed for {video}: {r.stderr.strip()}")
    if not audio_out.is_file() or audio_out.stat().st_size == 0:
        raise RuntimeError(f"ffmpeg produced no audio for {video}: the video may have no audio track")
    return audio_out


def has_audio_stream(video: Path) -> bool:
    """True if ffprobe finds at least one audio stream."""
    cmd = ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
           "-of", "csv=p=0", str(video)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return r.returncode == 0 and bool(r.stdout.strip())
