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

`config.json` sits next to the script. Relative `baseFolder` and `logFile` paths resolve against the config file's directory.

| Key | Meaning |
|---|---|
| `baseFolder` | Root of the video share (`/volume1/video`) |
| `torrentFolder` | Download folder under `baseFolder` |
| `tvShowFolder` | Default destination under `baseFolder` |
| `logFile` | Log file path |
| `validExtensions` | Video extensions to process |
| `altshows` | Named groups, each with its own `tvShowFolder` and a list of `shows` |

To route a show to an alt folder, add its name to the group's `shows` list exactly as it appears after normalization (dots become spaces, e.g. `Poldark 2015`). New groups need no code change.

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
python3 organize.py --config test_data/config.json --debug
find test_data -type f | sort
```

`make_test_data.py` copies `config.json` into `test_data/` with local paths and creates empty dummy episodes (default and alt-show cases). `test_data/` is gitignored and rebuilt on every run.
