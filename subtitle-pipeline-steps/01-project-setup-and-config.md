# Step 01 — Project setup and config

## Goal
Create the project skeleton and one central `config.py`, so that every other module reads its settings from a single place.

## Create

```
subtitle-app/
├── input/              # user puts mp4 files here (keep an empty .gitkeep)
├── output/             # versioned results (keep an empty .gitkeep)
├── .env.example
├── .gitignore
├── requirements.txt
└── config.py
```

### `requirements.txt`
```
assemblyai
srt
python-dotenv
```
Don't pin exact versions unless something breaks. If you do pin, use the current latest versions.

### `.env.example`
```
ASSEMBLYAI_API_KEY=your-assemblyai-key-here
```
The user copies this file to `.env`. Do **not** put `ANTHROPIC_API_KEY` here, because translation uses the Claude Pro login.

### `.gitignore`
Ignore `.env`, `input/*`, `output/*` (but keep the `.gitkeep` files), `__pycache__/` and `.venv/`.

### `config.py`
Load `.env` with `python-dotenv`, then expose plain module-level constants:

| Name | Default | Meaning |
|---|---|---|
| `BASE_DIR` | folder containing `config.py` | project root |
| `INPUT_DIR` | `BASE_DIR / "input"` | where mp4s are read |
| `OUTPUT_DIR` | `BASE_DIR / "output"` | where versions are written |
| `ASSEMBLYAI_API_KEY` | from env, `""` if missing | AssemblyAI key |
| `SOURCE_LANGUAGE` | `"ko"` | AssemblyAI `language_code` |
| `CHARS_PER_CAPTION` | `32` | max characters per Korean caption in the exported SRT |
| `REUSE_TRANSCRIPTS` | `True` | copy `.ko.srt` from the latest earlier version if it exists |
| `CLAUDE_MODEL` | `"sonnet"` | passed to `claude -p --model` |
| `TRANSLATE_CHUNK_SIZE` | `150` | subtitle entries per `claude -p` call |
| `TRANSLATE_CONTEXT_LINES` | `3` | previously translated lines sent as context |
| `TRANSLATE_RETRIES` | `2` | retries per chunk when validation fails |
| `CLAUDE_TIMEOUT_SECONDS` | `600` | timeout per `claude -p` call |
| `GLOSSARY` | `{}` | optional `{"화성": "harmony", "코드": "chord"}` added to the prompt |
| `VIDEO_CONTEXT` | `"Korean lessons on music theory and guitar."` | one-line topic description for the translator |
| `SUBTITLE_MODE` | `"soft"` | `"soft"` or `"burn"` |
| `BURN_CRF` | `20` | x264 quality for burn mode |
| `BURN_PRESET` | `"veryfast"` | x264 preset for burn mode |
| `KEEP_AUDIO` | `False` | keep the extracted audio file after transcription |

Every value should be easy to edit by hand, with a one-line comment above each.

## Acceptance check
- `python -m venv .venv`, activate it, then `pip install -r requirements.txt` succeeds.
- `python -c "import config; print(config.INPUT_DIR, config.SUBTITLE_MODE)"` prints the input path and `soft`.
- With `.env` missing, importing `config` still works (the key is just empty). Missing keys are reported later, by `check_setup.py`.
