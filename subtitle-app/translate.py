"""Translate .ko.srt -> .en.srt with `claude -p`. Timestamps never go to the model.

Pass 1 translates chunk by chunk (saved as .en.draft.srt); pass 2 (REFINE_PASS) reviews the
draft against the Korean and fixes errors and inconsistent terms. Every call sees the whole
Korean transcript (SEND_FULL_TRANSCRIPT) so each line is translated knowing the full lesson.
"""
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


def header(episode: str, full_korean: str) -> str:
    glossary = "\n".join(f"{k} = {v}" for k, v in config.GLOSSARY.items()) or "none"
    full = (f"\nFull Korean transcript of this episode (reference only, so you understand the whole lesson; "
            f"it was auto-transcribed and has errors):\n{full_korean}\n") if config.SEND_FULL_TRANSCRIPT else ""
    return f"""About these videos:
{config.VIDEO_CONTEXT}

Episode: {episode or "unknown"}

Glossary (always use these translations):
{glossary}
{full}"""


def translate_prompt(head: str, lines: list[tuple[int, str]], context: list[str]) -> str:
    return f"""You are translating Korean subtitles to accurate, natural, concise English.
{head}
Rules:
- Translate every line. Return exactly one output line per input line.
- Keep the [number] prefix of each line unchanged.
- Keep lines short enough to read on screen; do not merge or split lines.
- Korean often omits the subject; use the context to choose the right one.
- Accuracy first: get the music theory right, using the full transcript to understand what is meant.
- Output ONLY the translated lines in the same format. No notes, no code fences.

Context (already translated, do not output these):
{chr(10).join(context) or "none"}

Translate these lines:
{chr(10).join(f"[{i}] {t}" for i, t in lines)}
"""


def refine_prompt(head: str, pairs: list[tuple[int, str, str]], context: list[str]) -> str:
    return f"""You are a music-theory expert reviewing a draft English translation of Korean subtitles.
{head}
Each line below is: [number] Korean ||| draft English.
Rules:
- Return the final English for every line as "[number] English", one per line, same numbers.
- Use your knowledge of music theory and piano playing to understand what the teacher means:
  which chord, degree, interval, voicing or hand movement is being described, and how it resolves.
  Use that understanding to verify the draft and to see through speech-recognition errors.
- Respect the content: translate what the teacher says, not what a textbook would say. Do not add
  explanations, names or notes the teacher did not say, do not "correct" the teacher, and keep their
  own wording, examples and casual tone. Only fix the translation, never the lesson.
- Fix mistranslations, misread speech-recognition errors, terms that are inconsistent with the
  glossary or earlier lines, and unnatural phrasing. Keep good lines as they are.
- Each line must still match its own Korean line: do not move content between lines, merge or split.
- Keep lines short enough to read on screen.
- Output ONLY the final lines. No Korean, no notes, no code fences.

Final English of the lines just before these (context, do not output these):
{chr(10).join(context) or "none"}

Review these lines:
{chr(10).join(f"[{i}] {ko} ||| {en}" for i, ko, en in pairs)}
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


def ask_lines(prompt: str, sent: set[int]) -> dict[int, str]:
    """Call Claude, parse [n] lines, require exactly the sent indices; retry on bad replies."""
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


def run_pass(subs, label, make_prompt) -> dict[int, str]:
    """Run make_prompt(chunk, context) over chunks; context = last N results of this pass."""
    done: dict[int, str] = {}
    n = config.TRANSLATE_CHUNK_SIZE
    for start in range(0, len(subs), n):
        chunk = subs[start:start + n]
        context = [done[s.index] for s in subs[max(0, start - config.TRANSLATE_CONTEXT_LINES):start]]
        print(f"    {label} chunk {start // n + 1}/{(len(subs) + n - 1) // n}")
        done.update(ask_lines(make_prompt(chunk, context), {s.index for s in chunk}))
    return done


def write_srt(subs, texts: dict[int, str], path: Path) -> None:
    out = [srt.Subtitle(index=s.index, start=s.start, end=s.end, content=texts[s.index]) for s in subs]
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(srt.compose(out, reindex=False), encoding="utf-8")
    tmp.replace(path)  # atomic: --resume never sees a half-written file


def translate_srt(ko_srt: Path, en_srt: Path, episode: str = "") -> Path:
    subs = list(srt.parse(ko_srt.read_text(encoding="utf-8")))
    ko = {s.index: " ".join(s.content.split()) for s in subs}
    head = header(episode, " ".join(ko.values()))

    draft_path = en_srt.with_name(en_srt.name.replace(".en.srt", ".en.draft.srt"))
    if draft_path.exists():  # pass 1 already done (e.g. stopped during refinement): reuse it
        print("    draft exists, skipping first pass")
        draft = {s.index: s.content for s in srt.parse(draft_path.read_text(encoding="utf-8"))}
    else:
        draft = run_pass(subs, "translate", lambda chunk, ctx: translate_prompt(
            head, [(s.index, ko[s.index]) for s in chunk], ctx))
        write_srt(subs, draft, draft_path)

    final = draft
    if config.REFINE_PASS:
        final = run_pass(subs, "refine", lambda chunk, ctx: refine_prompt(
            head, [(s.index, ko[s.index], draft[s.index]) for s in chunk], ctx))
    write_srt(subs, final, en_srt)
    return en_srt
