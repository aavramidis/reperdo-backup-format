# Gathering sources on a laptop

Goal: end with a **restoreable backup bundle**, not only a spreadsheet. ReperDo CSV import can create songs and playlists. It **cannot** attach PDFs, audio, or video.

Use original work, public-domain lyrics, or material you have the right to store. This repository’s examples are short original songs.

## 1. Excel / CSV song list

ReperDo’s in-app CSV importer (Settings → Import songs from CSV) expects a header row with a `title` column. The same columns are useful when building a backup on a laptop.

Canonical columns:

```text
title,lyrics,chords,type,artist,key_signature,time_signature,accent_pattern_text,composer,lyricist,is_favorite,playlist_names
```

| Column | Notes |
| --- | --- |
| `title` | Required. Empty titles are skipped |
| `lyrics` | Use `[[BR]]` for a newline inside a cell |
| `chords` | Use `[[SECTION]] [Name]` before each chord block; `[[BR]]` for line breaks |
| `type`, `artist`, `key_signature`, `time_signature`, `accent_pattern_text`, `composer`, `lyricist` | Metadata |
| `is_favorite` | `true` / `1` / `yes` (case-insensitive) |
| `playlist_names` | Comma-separated playlist names |

Rules that match the app:

- UTF-8 (Excel: **CSV UTF-8**)
- Header names are matched case-insensitively
- Default delimiter is comma. If the first row is a single cell containing semicolons, the app re-parses with `;`
- `[[BR]]` becomes a real newline
- `[[SECTION]] [Verse 1]` starts a named chord section

This repo’s adapter:

```bash
python3 tools/csv_to_library.py songs.csv --out work/library.json
```

That writes `library.json` only. You still attach media and run the packer.

The in-app CSV template example (public-domain hymn, shipped with ReperDo) uses the same placeholders. Do not copy copyrighted charts into this public repo.

## 2. Word / Pages / lyrics documents

- Copy lyrics into the `lyrics` field (plain text, real newlines in JSON).
- If the document is a **score**, export **PDF** and attach that PDF.
- Do not pack `.docx` or `.pages` as song attachments. Those types are not in the attachment model.

Chord lines can go in `chordSections` as `{ "name": "Verse", "chordText": "G C G" }`.

## 3. Downloaded MP3 / M4A

1. Keep only files you may store.
2. Convert to `.mp3` or `.m4a` ([MEDIA.md](MEDIA.md)).
3. Place the file under `work/attachments/<songId>/<attachmentId>.mp3` (or `.m4a`).
4. Add an attachment row on that song:

```json
{
  "id": "<attachmentId>",
  "relativePath": "attachments/<songId>/<attachmentId>.m4a",
  "type": "audio",
  "displayName": "original-download-name.m4a",
  "audioSource": "imported"
}
```

## 4. Videos

1. Convert to the practice-video profile ([MEDIA.md](MEDIA.md)).
2. Store muted `.mp4` plus sibling `.soundtrack.m4a`.
3. Set song attachment `type` to `video` and `soundtrackRelativePath`.
4. Pack as **formatVersion 2**.

## 5. PDFs and photos

- Prefer one PDF per score when you have a multi-page chart.
- Photos: JPEG or PNG, orientation baked in.
- Optional markup sidecars are not required for a first restore.

## 6. MusicXML / MuseScore

Keep `.musicxml`, `.xml`, `.mxl`, `.mscx`, or `.mscz`. Set `type` to `musicXml`.

## 7. Work folder, then pack

Recommended laptop layout:

```text
work/
  library.json          # songs map, playlists, songSets
  attachments/
    <songId>/
      <attachmentId>.pdf
      <attachmentId>.mp3
      <attachmentId>.mp4
      <attachmentId>.soundtrack.m4a
```

Then:

```bash
python3 tools/reperdo_pack.py work --out dist
python3 tools/validate_bundle.py dist/reperdo-backup-…
```

Copy the resulting `reperdo-backup-…` folder to the phone and follow [IMPORT.md](IMPORT.md).

## 8. What CSV cannot do

| Need | CSV in the app | Backup bundle |
| --- | --- | --- |
| Create songs and playlists | Yes | Yes |
| Attach PDF / image / MusicXML | No | Yes |
| Attach reference audio | No | Yes |
| Attach practice video | No | Yes |
| Restore a whole library onto a new phone | No | Yes |

If the destination is a new device, pack a backup.
