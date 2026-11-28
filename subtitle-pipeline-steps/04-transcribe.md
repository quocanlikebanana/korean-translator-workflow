# Step 04 — Korean transcription (`transcribe.py`)

## Goal
Send the audio to AssemblyAI and save a **Korean SRT** with correct timestamps.

## Background (check against the current AssemblyAI docs)
- Use the official Python SDK (`pip install assemblyai`).
- Korean is **not** supported by Universal-3.5 Pro. When `speech_models` isn't set, AssemblyAI's default falls back to **Universal-2** for Korean automatically. So set `language_code="ko"` and **leave `speech_models` unset**, unless the current docs say a newer model supports Korean.
- The old singular `speech_model` parameter is deprecated. Don't use it.
- The SDK exports SRT directly with `transcript.export_subtitles_srt(chars_per_caption=...)`.

## Function

```python
def transcribe_to_srt(audio: Path, srt_out: Path) -> Path
```
1. Set `aai.settings.api_key = config.ASSEMBLYAI_API_KEY`. If it's empty, raise a clear error: "ASSEMBLYAI_API_KEY is not set — copy .env.example to .env".
2. `cfg = aai.TranscriptionConfig(language_code=config.SOURCE_LANGUAGE)`
3. `transcript = aai.Transcriber(config=cfg).transcribe(str(audio))`. The SDK uploads the file and waits until the job finishes.
4. If `transcript.status` is an error, raise `RuntimeError(f"AssemblyAI failed for {audio}: {transcript.error}")`.
5. `srt_text = transcript.export_subtitles_srt(chars_per_caption=config.CHARS_PER_CAPTION)`
6. If `srt_text.strip()` is empty, raise an error saying no speech was detected (the episode may be music only).
7. Write the file as UTF-8 and return its path.
8. Log the transcript ID, which helps with AssemblyAI support and debugging.

Don't retry automatically in a loop. One failure means a clear error message, and `main.py` moves on to the next video. This avoids surprise charges from runaway retries.

## Acceptance check
- On the 60-second sample, it produces a `.ko.srt` with Korean text and valid `HH:MM:SS,mmm --> HH:MM:SS,mmm` timestamps.
- `python -c "import srt; print(len(list(srt.parse(open('<file>', encoding='utf-8').read()))))"` prints a number greater than 0.
- With a wrong API key, the error message clearly says the key is invalid. Don't print the key itself.
