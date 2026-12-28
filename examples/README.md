# Example fixtures

Tiny original songs for format inspection. Lyrics are original short lines written for this repository. Media files are generated tones, a one-page placeholder PDF, and a one-second color clip — not copyrighted repertoire.

| Folder | Contents |
| --- | --- |
| [metadata-only/](metadata-only/) | formatVersion 1, empty ZIP, one song + playlist |
| [pdf-and-mp3/](pdf-and-mp3/) | formatVersion 1, PDF score + MP3 reference audio |
| [video/](video/) | formatVersion 2, muted MP4 + sibling `.soundtrack.m4a` |
| [legacy-zip/](legacy-zip/) | Legacy single ZIP with `manifest.json` inside |

Rebuild (needs Python 3 and ffmpeg):

```bash
python3 tools/build_examples.py
python3 tools/validate_bundle.py examples/metadata-only/reperdo-backup-example-metadata
python3 tools/validate_bundle.py examples/pdf-and-mp3/reperdo-backup-example-pdf-mp3
python3 tools/validate_bundle.py examples/video/reperdo-backup-example-video
```

These fixtures are small enough to import on a free library (fewer than 12 user songs). Use **Replace** only on a spare device or after backing up the phone.
