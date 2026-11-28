"""Write the output MP4 with English subtitles (soft track or burned in)."""
import subprocess
from pathlib import Path

import config


def mux(video: Path, en_srt: Path, out_mp4: Path, mode: str = config.SUBTITLE_MODE) -> Path:
    tmp = out_mp4.with_name(out_mp4.stem + ".tmp.mp4").resolve()
    base = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(Path(video).resolve())]
    if mode == "soft":
        cmd = base + ["-i", str(en_srt.resolve()), "-map", "0:v", "-map", "0:a?", "-map", "1:0",
                      "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                      "-metadata:s:s:0", "language=eng", "-metadata:s:s:0", "title=English",
                      "-disposition:s:0", "default", str(tmp)]
    elif mode == "burn":
        print("    burn mode re-encodes the whole video; this is slow")
        # cwd=en_srt.parent + bare filename: avoids subtitles= filter escaping issues (C:, spaces, Unicode)
        cmd = base + ["-vf", f"subtitles={en_srt.name}", "-c:v", "libx264", "-preset", config.BURN_PRESET,
                      "-crf", str(config.BURN_CRF), "-c:a", "copy", str(tmp)]
    else:
        raise ValueError(f"unknown subtitle mode {mode!r} (use 'soft' or 'burn')")
    r = subprocess.run(cmd, cwd=en_srt.parent, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", check=False)
    if r.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg {mode} mux failed for {video}: {r.stderr.strip()}")
    tmp.replace(out_mp4)
    return out_mp4
