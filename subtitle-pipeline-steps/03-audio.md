# Step 03 — Audio extraction (`audio.py`)

## Goal
Extract a small mono audio file from the MP4, so that the AssemblyAI upload is fast. A 1-hour MP4 might be several GB; the audio is about 30 MB.

## Function

```python
def extract_audio(video: Path, audio_out: Path) -> Path
```
Run:
```
ffmpeg -y -hide_banner -loglevel error -i <video> -vn -ac 1 -ar 16000 -c:a libmp3lame -b:a 64k <audio_out>
```
- `-vn` drops the video, and `-ac 1 -ar 16000` makes mono 16 kHz audio, which is all speech recognition needs.
- If ffmpeg returns non-zero, raise `RuntimeError(f"ffmpeg audio extraction failed for {video}: {stderr}")`.
- If the output is missing or 0 bytes, raise an error saying the video may have no audio track.

Also add a helper used by later steps and by `check_setup.py`:
```python
def has_audio_stream(video: Path) -> bool
```
Use `ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 <video>` and return `True` if anything is printed.

## Acceptance check
- On a 60-second sample clip, `extract_audio` produces an `.mp3` of roughly 0.5 MB that plays correctly.
- With a non-existent input path, it raises a clear `RuntimeError` that includes ffmpeg's message.
