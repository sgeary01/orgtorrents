# orgtorrents

Files TV episodes downloaded by torrent into show and season folders on the NAS.

```
Bittorrent/The.Walking.Dead.S11E24.1080p.WEB.h264-GOSSIP.mkv
  -> TV Shows - SMG/The Walking Dead/Season 11/The.Walking.Dead.S11E24.mkv
```

## How it works

For each item in `<baseFolder>/<torrentFolder>`:

1. Skip anything without a valid extension (`validExtensions`). Extensionless files over 5 MB are assumed to be `.mkv`. Synology `@` folders are skipped.
2. Normalize the name: `_`, spaces and `+` become `.`, words are title-cased, `4x07` and `407` become `S04E07`, and everything after the SxxExx tag (quality, group) is dropped.
3. Pick the destination: if the series name matches a show in an `altshows` group (case-insensitive, first group wins), use that group's `tvShowFolder`; otherwise the default `tvShowFolder`.
4. Move to `<tvShowFolder>/<Series Name>/Season N/`. If the episode already exists, it is replaced only when the download is a REPACK, PROPER or 1080p; otherwise the new copy is deleted.
5. If the episode came inside its own subfolder, the subfolder is removed.

## Config

`config.json` sits next to the script. Relative `baseFolder`, `logFile` and `statusFile` paths resolve against the config file's directory.

| Key | Meaning |
|---|---|
| `baseFolder` | Root of the video share (`/volume1/video`) |
| `torrentFolder` | Download folder under `baseFolder` |
| `tvShowFolder` | Default destination under `baseFolder` |
| `logFile` | Log file path |
| `statusFile` | Optional. Internal state between runs. Defaults to `<logFile>.status.json` |
| `validExtensions` | Video extensions to process |
| `altshows` | Named groups, each with its own `tvShowFolder` and a list of `shows` |

To route a show to an alt folder, add its name to the group's `shows` list exactly as it appears after normalization (dots become spaces, e.g. `Poldark 2015`). New groups need no code change.

## Logging

Everything is in `logFile`.

- **Busy runs** write one line per action (`Moved`, `Replaced`, `Duplicate`, `Unprocessed`) plus a `Run complete` summary.
- **Idle runs** write a single `IDLE` line. If the log already ends with one, it is replaced, not added to, so a stretch of idle runs is always one line showing the latest check, how many checks in a row, and when the stretch began.
- **Files that can't be filed** (no SxxExx tag, move failed) are logged once as `Unprocessed`, then listed on the `IDLE` line while they stay stuck.
- **The log rotates** at 1 MB, keeping 3 old copies (`.log.1` to `.log.3`).
- **`-d` / `--debug`** logs everything, including idle runs.

```
2026-12-13 18:00:02 INFO    Moved     Grantchester.S09E02.mkv -> TV Shows - KRG/Grantchester/Season 9
2026-12-13 18:00:02 INFO    Run complete: 1 moved
2026-12-13 20:30:01 IDLE    No new files, 10 checks since 2026-12-13 18:15:01
```

`statusFile` is internal state: it remembers which files were already reported as unprocessed so they aren't logged every run.

## Usage

```
python3 organize.py                 # uses config.json next to the script
python3 organize.py -c other.json   # alternate config
python3 organize.py -d              # DEBUG logging
```

Requires Python 3.8+.

## Testing locally

```
python3 make_test_data.py
python3 organize.py --config test_data/config.json
cat test_data/organize.log test_data/organize.status.json
```

`make_test_data.py` copies `config.json` into `test_data/` with local paths and creates empty dummy episodes (default and alt-show cases). `test_data/` is gitignored and rebuilt on every run.
