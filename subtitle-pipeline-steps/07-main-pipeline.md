# Step 07 — Pipeline runner (`main.py`)

## Goal
One command processes every video. One broken file doesn't stop the others, and a stopped run can be resumed.

## Command line (use `argparse`)
```
python main.py                      # new version, process everything
python main.py --resume 20261128-153045   # continue inside that version
python main.py --mode burn          # override SUBTITLE_MODE for this run
python main.py --only harmony-basics/ep01.mp4   # process one file (relative to input/), for testing
python main.py --dry-run            # list what would be done, no API calls
```

## Flow
1. Choose the version folder:
   - with `--resume X`: use `OUTPUT_DIR/X`, and exit with an error if it doesn't exist;
   - otherwise: `paths.new_version_id()`, then create the folder.
2. `videos = paths.find_videos(config.INPUT_DIR)`. If the list is empty, print where the files should go and exit 1.
3. Print a plan: the version folder, the number of videos, the subtitle mode and the Claude model.
4. For each video, run `process_video(...)` inside `try/except`:
   - **Transcript:** if `ko_srt` exists → skip. Otherwise, if `REUSE_TRANSCRIPTS` is on and `find_reusable_transcript(...)` finds one → copy it. Otherwise → `extract_audio` → `transcribe_to_srt` → delete the audio unless `KEEP_AUDIO` is on.
   - **Translation:** if `en_srt` exists → skip, otherwise `translate_srt`.
   - **Mux:** if the output `mp4` exists → skip, otherwise `mux`.
   - Print one progress line per step, for example `[3/12] advanced/chords/ep01.mp4 — translating…`.
5. Error handling:
   - `UsageLimitError` (from translate.py): **stop the whole run**, then print:
     `Claude usage limit reached. Wait for the limit to reset, then run: python main.py --resume <version>`
   - Any other exception: record it as failed (file + short message) and **continue** with the next video.
   - `KeyboardInterrupt`: stop and print the same resume command.
6. At the end, print a summary: the number done, skipped and failed; each failed file with its error; the version folder path; and the resume command if anything failed.
7. Also write everything that was printed to `output/<version>/run.log` (append, UTF-8).
8. Exit code `0` if every file succeeded, otherwise `1`.

## Keep it simple
- Use plain `print` plus a small helper that also appends to `run.log`. There's no need for the `logging` module configuration.
- Process one video at a time (no parallelism). It's easier to follow, and it keeps Claude usage predictable.

## Acceptance check
- With 2 sample clips in different subfolders: `python main.py` produces the mirrored tree under a new version folder with `.ko.srt`, `.en.srt` and `.mp4` for both.
- Run `python main.py` again: a **new** version folder appears, the `.ko.srt` files are **copied** from the previous version (the log says "reused"), and AssemblyAI isn't called.
- Kill the run (Ctrl+C) during translation, then `--resume <version>`: finished files are skipped and the rest complete.
- Put a corrupt `.mp4` (e.g. a renamed text file) in `input/`: it's reported as failed, the other files still finish, and the exit code is 1.
