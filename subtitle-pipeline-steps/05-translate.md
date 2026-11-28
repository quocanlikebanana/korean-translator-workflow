# Step 05 — Translation with Claude (`translate.py`)

## Goal
Turn the `.ko.srt` into an `.en.srt` with **exactly the same entries and timestamps**. Only the text is translated.

## Key rule: never let the model touch the timestamps
Parse the SRT with the `srt` library. Send Claude only **index + text**, and rebuild the SRT from the original timestamps. This prevents timing drift and lost lines.

## How `claude -p` is called
```python
cmd = ["claude", "-p", "--model", config.CLAUDE_MODEL]
env = os.environ.copy()
env.pop("ANTHROPIC_API_KEY", None)   # force the Pro login, never API billing
result = subprocess.run(cmd, input=prompt_text, capture_output=True, text=True,
                        encoding="utf-8", env=env, timeout=config.CLAUDE_TIMEOUT_SECONDS)
```
- Send the whole prompt (instructions + lines) through **stdin**, which avoids command-line length limits on Windows.
- Check `claude --help` for the current flag names. If `--model` has been renamed, adapt.
- If the return code isn't zero, raise `ClaudeError` with stderr. If stderr/stdout mentions a usage limit or rate limit, raise `UsageLimitError` (a subclass), so `main.py` can stop the whole run cleanly and print resume instructions.

## Prompt format
```
You are translating Korean subtitles to natural, concise English.
Topic: {config.VIDEO_CONTEXT}
Glossary (always use these translations): {glossary lines, or "none"}

Rules:
- Translate every line. Return exactly one output line per input line.
- Keep the [number] prefix of each line unchanged.
- Keep lines short enough to read on screen; do not merge or split lines.
- Korean often omits the subject; use the context to choose the right one.
- Output ONLY the translated lines in the same format. No notes, no code fences.

Context (already translated, do not output these):
{last N translated lines, or "none"}

Translate these lines:
[1] 안녕하세요 오늘은 화성에 대해 배워보겠습니다
[2] ...
```
- Use the original SRT index numbers in the `[n]` prefix.
- If a caption has several text lines, join them with a space before sending.

## Functions

```python
def translate_srt(ko_srt: Path, en_srt: Path) -> Path
```
1. Parse `ko_srt` into a list of `srt.Subtitle`.
2. Split it into chunks of `config.TRANSLATE_CHUNK_SIZE`.
3. For each chunk, call `translate_chunk(...)`, passing the last `TRANSLATE_CONTEXT_LINES` English lines as context.
4. Build new `srt.Subtitle` objects with the **original** index, start and end, and the English content.
5. Write `srt.compose(...)` to `en_srt` as UTF-8.
6. **Write to a temp file and rename it at the end**, so a crash never leaves a half-finished `.en.srt` that `--resume` would treat as done.

```python
def translate_chunk(lines: list[tuple[int, str]], context: list[str]) -> dict[int, str]
```
- Build the prompt and call `claude -p`.
- Parse the output with the regex `^\[(\d+)\]\s*(.*)$`, one match per line, ignoring blank lines and anything else.
- **Validate:** the set of returned indices must equal the set that was sent, and no text may be empty.
- If validation fails, retry up to `config.TRANSLATE_RETRIES` times. If it still fails, raise `TranslationError` listing the missing or extra indices.

## Acceptance check
- On the sample `.ko.srt`, the `.en.srt` has the **same number of entries** and **byte-identical timestamp lines** as the input. Write a quick comparison script to confirm this.
- The English reads naturally and contains no leftover Korean.
- With `ANTHROPIC_API_KEY` set to a fake value in your shell, translation still works, which proves the Pro login is used.
