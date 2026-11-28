"""Translate .ko.srt -> .en.srt with `claude -p`. Timestamps never go to the model."""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import srt

import config

LINE_RE = re.compile(r"^\[(\d+)\]\s*(.*)$")
LIMIT_RE = re.compile(r"usage limit|rate limit|limit reached|limit will reset", re.IGNORECASE)


class ClaudeError(RuntimeError):
    pass


class UsageLimitError(ClaudeError):
    pass


class TranslationError(RuntimeError):
    pass


def build_prompt(lines: list[tuple[int, str]], context: list[str]) -> str:
    glossary = "\n".join(f"{k} = {v}" for k, v in config.GLOSSARY.items()) or "none"
    body = "\n".join(f"[{i}] {t}" for i, t in lines)
    return f"""You are translating Korean subtitles to natural, concise English.
About these videos:
{config.VIDEO_CONTEXT}

Glossary (always use these translations): {glossary}

Rules:
- Translate every line. Return exactly one output line per input line.
- Keep the [number] prefix of each line unchanged.
- Keep lines short enough to read on screen; do not merge or split lines.
- Korean often omits the subject; use the context to choose the right one.
- Output ONLY the translated lines in the same format. No notes, no code fences.

Context (already translated, do not output these):
{chr(10).join(context) or "none"}

Translate these lines:
{body}
"""


def call_claude(prompt: str) -> str:
    cmd = [shutil.which("claude") or "claude", "-p", "--model", config.CLAUDE_MODEL]
    env = os.environ.copy()
    env.pop("ANTHROPIC_API_KEY", None)  # force the Pro login, never API billing
    # Neutral cwd so a project CLAUDE.md is not loaded into the translation prompt.
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env, timeout=config.CLAUDE_TIMEOUT_SECONDS,
                       cwd=tempfile.gettempdir(), check=False)
    msg = (r.stderr.strip() or r.stdout.strip())[:1000]
    # Limit text only counts when the reply isn't a translation (a subtitle could say "rate limit").
    no_lines = not re.search(r"^\[\d+\]", r.stdout, re.MULTILINE)
    if (r.returncode != 0 or no_lines) and LIMIT_RE.search(r.stderr + r.stdout):
        raise UsageLimitError(f"Claude usage limit: {msg}")
    if r.returncode != 0:
        raise ClaudeError(f"claude -p failed (exit {r.returncode}): {msg}")
    return r.stdout


def translate_chunk(lines: list[tuple[int, str]], context: list[str]) -> dict[int, str]:
    sent = {i for i, _ in lines}
    prompt = build_prompt(lines, context)
    for _ in range(config.TRANSLATE_RETRIES + 1):
        got = {}
        for raw in call_claude(prompt).splitlines():
            m = LINE_RE.match(raw.strip())
            if m:
                got[int(m.group(1))] = m.group(2).strip()
        missing, extra = sent - got.keys(), got.keys() - sent
        empty = [i for i, t in got.items() if not t]
        if not missing and not extra and not empty:
            return got
    raise TranslationError(f"bad reply after retries: missing={sorted(missing)} extra={sorted(extra)} empty={empty}")


def translate_srt(ko_srt: Path, en_srt: Path) -> Path:
    subs = list(srt.parse(ko_srt.read_text(encoding="utf-8")))
    english: dict[int, str] = {}
    n = config.TRANSLATE_CHUNK_SIZE
    for start in range(0, len(subs), n):
        chunk = subs[start:start + n]
        context = [english[s.index] for s in subs[max(0, start - config.TRANSLATE_CONTEXT_LINES):start]]
        print(f"    chunk {start // n + 1}/{(len(subs) + n - 1) // n}")
        english.update(translate_chunk([(s.index, " ".join(s.content.split())) for s in chunk], context))
    out = [srt.Subtitle(index=s.index, start=s.start, end=s.end, content=english[s.index]) for s in subs]
    tmp = en_srt.with_name(en_srt.name + ".tmp")
    tmp.write_text(srt.compose(out, reindex=False), encoding="utf-8")
    tmp.replace(en_srt)  # atomic: --resume never sees a half-written .en.srt
    return en_srt
