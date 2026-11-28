"""Korean transcription with AssemblyAI -> .ko.srt."""
from pathlib import Path

import assemblyai as aai

import config


def transcribe_to_srt(audio: Path, srt_out: Path) -> Path:
    if not config.ASSEMBLYAI_API_KEY:
        raise RuntimeError("ASSEMBLYAI_API_KEY is not set — copy .env.example to .env")
    aai.settings.api_key = config.ASSEMBLYAI_API_KEY
    # speech_models left unset on purpose: for Korean, AssemblyAI falls back to Universal-2.
    # (Checked against assemblyai SDK 1.10; the old singular speech_model is deprecated.)
    cfg = aai.TranscriptionConfig(language_code=config.SOURCE_LANGUAGE)
    try:
        transcript = aai.Transcriber(config=cfg).transcribe(str(audio))
    except aai.types.TranscriptError as e:  # upload/auth failures, e.g. 401 invalid key
        raise RuntimeError(f"AssemblyAI request failed for {audio} (is ASSEMBLYAI_API_KEY valid?): {e}") from e
    if transcript.status == aai.TranscriptStatus.error:
        raise RuntimeError(f"AssemblyAI failed for {audio}: {transcript.error}")
    print(f"    AssemblyAI transcript id: {transcript.id}")
    srt_text = transcript.export_subtitles_srt(chars_per_caption=config.CHARS_PER_CAPTION)
    if not srt_text.strip():
        raise RuntimeError(f"No speech detected in {audio} (the episode may be music only)")
    srt_out.write_text(srt_text, encoding="utf-8")
    return srt_out
