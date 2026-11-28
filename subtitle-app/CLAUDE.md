# Korean → English subtitle pipeline

Python CLI: for every `.mp4` under `input/`, transcribes Korean (AssemblyAI), translates to English (`claude -p`, Pro login) and writes an MP4 with English subtitles to `output/<version>/`.

Read RUNBOOK.md before helping the user run or fix this tool.
First step for any help request: `python check_setup.py`.

- Fix every `[FAIL]` from `check_setup.py` before anything else.
- Never delete or edit files in `input/` or in existing `output/<version>/` folders; to redo work, start a new run.
- Never set `ANTHROPIC_API_KEY` for this tool.
- Never print or commit the contents of `.env`.
- Test with `--only <one file>` before a full run.
- When a run stops partway, use `python main.py --resume <version>` instead of starting over.
- Read `output/<version>/run.log` to diagnose before suggesting fixes.
