# Step 06 — Put the subtitles into the MP4 (`mux.py`)

## Goal
Write the output MP4 with the English subtitles, using the mode set in `config.SUBTITLE_MODE`.

## Function

```python
def mux(video: Path, en_srt: Path, out_mp4: Path, mode: str = config.SUBTITLE_MODE) -> Path
```

### `soft` (default): an embedded subtitle track the viewer can toggle, no re-encode, fast
```
ffmpeg -y -hide_banner -loglevel error -i <video> -i <en_srt>
       -map 0:v -map 0:a? -map 1:0
       -c:v copy -c:a copy -c:s mov_text
       -metadata:s:s:0 language=eng -metadata:s:s:0 title=English
       -disposition:s:0 default
       <out_mp4>
```
- `0:a?` means the command still works if there is no audio stream.
- `-disposition:s:0 default` asks players to show the track by default. Some players still need the user to turn it on.

### `burn`: subtitles drawn into the frames, re-encoded, always visible
```
ffmpeg -y -hide_banner -loglevel error -i <video>
       -vf subtitles=<en_srt filename only>
       -c:v libx264 -preset {config.BURN_PRESET} -crf {config.BURN_CRF}
       -c:a copy
       <out_mp4>
```
- **Path escaping:** the `subtitles=` filter breaks on Windows drive letters (`C:`), backslashes, spaces and some Unicode. To avoid this, run ffmpeg with `cwd=en_srt.parent` and pass **only the filename** (`subtitles=ep01.en.srt`). Pass `video` and `out_mp4` as absolute paths.
- Print a note that burn mode is slow (it re-encodes the whole video).

### Both modes
- Write to a temporary name next to the output (e.g. `ep01.tmp.mp4`), then rename it to `out_mp4` once it succeeds.
- If ffmpeg returns non-zero, raise `RuntimeError` with stderr.
- Never write into `input/`.

## Acceptance check
- `soft`: the output plays in VLC and English subtitles can be selected or are shown. `ffprobe <out>` lists a `mov_text` subtitle stream. The file size is about the same as the input.
- `burn`: the subtitles are visible in any player (even a browser), and `ffprobe` shows no subtitle stream.
- Test `burn` with a file path that has a space and Korean characters in the folder name.
