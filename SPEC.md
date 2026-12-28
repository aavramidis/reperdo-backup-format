# ReperDo backup format specification

This document is the public interchange contract for a ReperDo **full-library** backup. Facts below were checked against the current ReperDo import/export implementation. Prefer the **current bundle**. Legacy ZIP is documented as compatibility.

- Format id: `"reperdo-backup"`
- Current app formatVersion: **2**
- Packs **without** any song attachment of type `video`: **formatVersion 1**
- Packs **with** any song attachment of type `video`: **formatVersion 2**
- Readers refuse `formatVersion` greater than 2 with a “requires a newer ReperDo” error
- Additive optional JSON fields are allowed; readers ignore unknown keys

Restore copies attachment files **as-is**. Import does not transcode.

---

## 1. Bundle layout

### 1.1 Current bundle (write this)

Folder name used by ReperDo manual export:

```text
reperdo-backup-YYYYMMDD-HHmmss/
```

The timestamp is the exporting device’s local clock (`DateTime.now()`), compact and sortable. Import does **not** require that exact folder name. Listing under `ReperDo/manual-backups` treats names that start with `reperdo-backup-` as backup folders. Tools in this repo also emit `reperdo-backup-<utc-compact>` so names stay unique and sortable.

**Single-part** (packed attachment estimate ≤ 1 GiB, or no attachments):

```text
reperdo-backup-20261228-151200/
  backup.reperdobackup
  manifest.json
  reperdo-backup-20261228-151200.zip
```

**Multi-part** when the first-fit-decreasing plan produces more than one bin:

```text
reperdo-backup-20261228-151200/
  backup.reperdobackup
  manifest.json
  reperdo-backup-20261228-151200-001-of-002.zip
  reperdo-backup-20261228-151200-002-of-002.zip
```

Rules:

| File | Role |
| --- | --- |
| `backup.reperdobackup` | UTF-8 JSON control file. **Import entry point.** New packs **must** write this visible name. |
| `.reperdobackup` | Legacy hidden control file. **Accepted on import.** Do not write it for new packs (iOS Files hides or mishandles leading-dot names). |
| `manifest.json` | Library payload. Lives **beside** the control file. **Not** inside ZIP parts in the current format. |
| `*.zip` | Attachment-only archives. ZIP entry paths use `/` and **must** start with `attachments/`. |

`manifest.json` is verified **before** library data is applied. If it is missing, the wrong size, or the SHA-256 does not match the control file, import fails.

ZIP parts never contain `manifest.json` in a current bundle. Extract ignores any entry that does not start with `attachments/`.

### 1.2 Legacy single ZIP (import compatibility)

Older exports were a single `.zip` with:

- `manifest.json` **inside** the ZIP
- attachment entries under `attachments/`

That form is still importable. Prefer the current bundle for anything you generate.

### 1.3 What the user must keep together

ReperDo needs `backup.reperdobackup` (or legacy `.reperdobackup`), `manifest.json`, and **every** ZIP part in the **same folder**. Partial restore is possible only after an explicit user confirmation; dropped parts lose those attachments while keeping titles, lyrics, chords, playlists, and song sets.

---

## 2. Control file: `backup.reperdobackup`

UTF-8 JSON, pretty-printed with two-space indent. Typical size is a few kilobytes.

Required recognition:

- `format` **must** be `"reperdo-backup"`
- `formatVersion` **must** be `1` or `2` for packs described here

### 2.1 Fields

| Field | Meaning |
| --- | --- |
| `format` | `"reperdo-backup"` |
| `formatVersion` | `1` if no song attachment `type` is `"video"`; `2` if any song attachment is a practice video |
| `bundleId` | Stable id for this export. App form: `<yyyyMMddTHHmmssSSSZ>-<4 hex>` |
| `createdAt` | ISO-8601 UTC with milliseconds, e.g. `2026-12-28T13:12:00.123Z` |
| `appVersion` | Informational. Laptop packs may use `"0"` or a tool version string |
| `appBuild` | Informational |
| `platform` | Informational (`ios`, `android`, `macos`, `linux`, `windows`, or a tool label) |
| `deviceLabel` | Informational |
| `attachmentScope` | What the export claimed to include (see below) |
| `manifest.fileName` | Always `"manifest.json"` for current packs |
| `manifest.sizeBytes` | **Exact** byte length of `manifest.json` |
| `manifest.sha256` | Lowercase hex SHA-256 of the **whole** `manifest.json` file |
| `libraryFingerprint` | Lowercase hex SHA-256 of the library-state fingerprint (export dedup). Import does not recompute it as a gate, but packs should fill it |
| `totalSizeBytes` | `manifest.sizeBytes` plus the sum of part `sizeBytes` |
| `totalParts` | `parts.length`. Always ≥ 1 |
| `parts` | One object per ZIP part, `index` ascending from 1 |
| `library` | Human summary for the pre-import dialog. **Not** a source of truth |

### 2.2 `attachmentScope`

Manual full backup with everything included:

```json
{
  "kind": "manual",
  "manualMode": "all",
  "includeVisual": true,
  "audioScope": "both",
  "includePdfAnnotationSidecars": true,
  "includeVideo": true
}
```

| Key | Values |
| --- | --- |
| `kind` | `"manual"` or `"auto"` |
| `manualMode` | Present for manual: `"all"`, `"visualOnly"`, `"audioOnly"`, `"none"` |
| `autoTier` | Present for auto: `"resume"`, `"debounced"`, `"periodic"` |
| `includeVisual` | Images, PDFs, MusicXML-family scores |
| `audioScope` | `"none"`, `"importedOnly"`, `"recordingsOnly"`, `"both"` |
| `includePdfAnnotationSidecars` | Pack `{attachmentId}.annotations.json` / PDF bookmarks when scores are included |
| `includeVideo` | Pack practice videos **and** their sibling `.m4a` soundtracks |

Laptop packs that include scores, audio, and optional video should use `manualMode: "all"` with visual, audio `both`, sidecars, and video as needed.

### 2.3 Each `parts[]` entry

| Field | Meaning |
| --- | --- |
| `index` | 1-based |
| `fileName` | Basename only. No path separators |
| `sizeBytes` | Exact byte length of that ZIP file |
| `sha256` | Lowercase hex SHA-256 of the **whole** ZIP file |
| `attachments` | Sorted list of packed relative paths in **this** part |

Part file names written by ReperDo:

- One part: `<bundleFolderName>.zip`
- Several parts: `<bundleFolderName>-<index padded>-of-<total padded>.zip`

Padding width is the decimal width of `totalParts` (two digits for 2–9 parts, three for 10–99, and so on). Import can also recover a renamed ZIP in the same folder if its hash matches.

The union of all `attachments` lists must equal the set of files packed from the library. Sidecar JSON and video soundtracks are included in those lists when packed.

### 2.4 `library` summary

```json
{
  "songs": 2,
  "songSets": 0,
  "playlists": 1,
  "attachments": {
    "images": 0,
    "pdfs": 1,
    "audio": 1,
    "musicXml": 0
  },
  "attachmentBytes": 12345
}
```

Counts in ReperDo’s writer:

- PDF: path ends with `.pdf`
- MusicXML-family: `.musicxml`, `.xml`, `.mxl`, `.mscx`, `.mscz`
- Audio (summary only): `.mp3`, `.m4a`, `.aac`, `.wav`
- Images (summary only): `.jpg`, `.jpeg`, `.png`, `.webp`, `.heic`

Video rows are real attachments even when this summary object does not count them separately.

### 2.5 SHA-256 rules for new packs

- Hash the **whole file**.
- Hex **must** be lowercase.
- Manifest hash is over the exact `manifest.json` bytes on disk (the same bytes whose length is `sizeBytes`).

**Import compatibility:** older ReperDo builds accidentally hashed ZIP parts from byte offset 256 KiB (`openRead` start). Current import accepts:

1. the full-file digest (what new packs must write), or
2. SHA-256 of `file[256 KiB..]`, or
3. for parts of 256 KiB or less, the SHA-256 of an empty stream

New packs **must not** write the legacy digest.

### 2.6 Example control file (structure)

```json
{
  "format": "reperdo-backup",
  "formatVersion": 1,
  "bundleId": "20261228T131200000Z-a1b2",
  "createdAt": "2026-12-28T13:12:00.000Z",
  "appVersion": "0",
  "appBuild": "0",
  "platform": "macos",
  "deviceLabel": "laptop-packer",
  "attachmentScope": {
    "kind": "manual",
    "manualMode": "all",
    "includeVisual": true,
    "audioScope": "both",
    "includePdfAnnotationSidecars": true,
    "includeVideo": false
  },
  "manifest": {
    "fileName": "manifest.json",
    "sizeBytes": 1234,
    "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "libraryFingerprint": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "totalSizeBytes": 5678,
  "totalParts": 1,
  "parts": [
    {
      "index": 1,
      "fileName": "reperdo-backup-20261228-151200.zip",
      "sizeBytes": 4444,
      "sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
      "attachments": [
        "attachments/song-id/file-id.pdf"
      ]
    }
  ],
  "library": {
    "songs": 1,
    "songSets": 0,
    "playlists": 0,
    "attachments": { "images": 0, "pdfs": 1, "audio": 0, "musicXml": 0 },
    "attachmentBytes": 1000
  }
}
```

Hashes and sizes in real files must match the bytes on disk.

---

## 3. `manifest.json` (library payload)

UTF-8 JSON. ReperDo writes two-space indent. The payload is the library export map.

### 3.1 Top-level keys

Minimum useful keys for a restoreable library:

| Key | Type | Notes |
| --- | --- | --- |
| `songs` | **object/map** | **Map key MUST equal `song.id`.** Hive lookup uses the map key. |
| `playlists` | array | Order is the library playlist order |
| `songSets` | object/map | Map key should equal `songSet.id` |

ReperDo also exports settings, catalogs, and UI prefs (`songTypes`, `peopleMaster`, `creditRoles`, `instruments`, theme, locale, PDF prefs, and others). A laptop pack may omit settings; **Replace** then keeps current defaults for missing keys where the importer falls back. Songs, playlists, and song sets are the library.

Optional stamp written by the app:

```json
"reperdoBackupContent": {
  "v": 1,
  "includeVisual": true,
  "audioScope": "both",
  "includePdfAnnotationSidecars": true,
  "includeVideo": true,
  "manual": true,
  "manualMode": "all"
}
```

Import strips `reperdoBackupContent` before applying library data.

Do **not** put the device license in the backup. Entitlement state is device-local and is not exported.

### 3.2 Song object

```json
{
  "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "title": "North Wind Reel",
  "lyrics": "First line\nSecond line",
  "chordSections": [
    { "name": "Verse", "chordText": "G C G" }
  ],
  "attachments": [],
  "isFavorite": false,
  "transposeSemitones": 0,
  "practicePitchSemitones": 0,
  "practiceTimeStretchPercent": 100,
  "practiceTransposeLinkedToChords": false
}
```

Optional fields include `youtubeUrl`, `metadata`, `practicePitchCents`, `metronomeBpm`, `metronomeStructureEnabled`, `metronomeMap`, `multitrackSessions`, `stageScoreAttachmentId`.

`metadata` (all optional):

- `type`, `artist`, `timeSignature`, `accentPatternText`, `keySignature`, `tempo`
- `composer`, `lyricist`, `movement`
- `artistPersonId`, `composerPersonId`, `lyricistPersonId`
- `additionalCredits` (array of credit rows)
- `rhythmPresetId`

`transposeSemitones` is clamped to `[-12, 12]` on read. Chord and lyric **text is stored as written**; transpose is a display offset.

### 3.3 Attachments

Each song `attachments` entry:

| Field | Meaning |
| --- | --- |
| `id` | Attachment UUID (or other stable id). Sidecars are named from this id |
| `relativePath` | POSIX path from app documents root |
| `type` | `image`, `pdf`, `musicXml`, `audio`, `multitrack`, or `video`. Missing type is treated as `image` (legacy) |
| `displayName` | Optional original filename, mainly for audio |
| `audioSource` | For `audio`: `imported`, `practiceRecording`, `practiceExport`, `scorePlaybackExport` |
| `invertColors` | Optional; PDF/image invert |
| A→B fields | Optional for `audio` and `video` |
| `soundtrackRelativePath` | **Required in practice for `video`**: sibling soundtrack path |
| `musicXml` | Optional interpretation block for `musicXml` |
| `multitrackSessionId` | For `multitrack` rows |

Current on-disk layout for a normal attachment:

```text
attachments/<songId>/<uuid>.<ext>
```

Example:

```text
attachments/7c9e6679-7425-40de-944b-e07fc1f90ae7/3fa85f64-5717-4562-b3fc-2c963f66afa6.pdf
```

ZIP entries use the same relative path with `/` separators.

**Practice video row:**

```json
{
  "id": "9b2c4e1a-0d8f-4a77-9c3e-1f2a3b4c5d6e",
  "relativePath": "attachments/<songId>/9b2c4e1a-0d8f-4a77-9c3e-1f2a3b4c5d6e.mp4",
  "type": "video",
  "displayName": "lesson.mp4",
  "soundtrackRelativePath": "attachments/<songId>/9b2c4e1a-0d8f-4a77-9c3e-1f2a3b4c5d6e.soundtrack.m4a"
}
```

- `relativePath` points at a **muted** H.264 `.mp4` (picture clock; no audio track in the stored app output).
- `soundtrackRelativePath` points at the sibling `.m4a`. The practice engine plays that file.
- The soundtrack is **not** a second reference-audio row.
- Any video row forces **formatVersion 2**. Older builds would mis-read video rows as images, so they must refuse v2.

**Sidecars** (optional, not listed as attachment rows; packed as extra files next to the score):

```text
attachments/<songId>/<attachmentId>.annotations.json    # pdf or image markup
attachments/<songId>/<attachmentId>.bookmarks.json     # pdf user bookmarks
```

Sidecar paths use the **attachment id**, not the media filename stem, when those differ. In current ReperDo storage the media file is `<attachmentId>.<ext>`, so the names line up.

Unknown attachment `type` values are **dropped** on read. Do not invent types.

### 3.4 Playlists

```json
{
  "id": "playlist-1",
  "name": "Sunday",
  "isFavorite": false,
  "entries": [
    { "type": "song", "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7" },
    { "type": "songSet", "id": "set-1", "notes": "no repeats" },
    { "type": "section", "id": "sec-1", "title": "Hymns" }
  ]
}
```

- `type: "song"` → `id` must be a song id in `songs`
- `type: "songSet"` → `id` must be a song-set id in `songSets`
- `type: "section"` → heading only; `title` must be non-blank
- Legacy playlists may use `songIds` instead of `entries`

**Playlist and song-set ids must resolve.** Broken references yield empty or skipped slots after restore.

Optional `notes` on song/set entries are performance notes. Optional `songNotes` on a set entry is a map of song id → note. Optional `performanceFocus` pins a row for rehearsal.

### 3.5 Song sets

```json
{
  "id": "set-1",
  "title": "Two reels",
  "songIds": ["song-a", "song-b"],
  "isFavorite": false
}
```

Every id in `songIds` must exist in `songs`.

### 3.6 IDs

Use UUID v4 strings unless you have a reason to match an existing library for Merge. Map keys and object `id` fields must agree for songs (and should agree for song sets).

Do not use the sample-library id prefix for user content. Sample provenance is a separate export key; this public spec does not document sample-library packing.

---

## 4. Split, ZIP, and empty libraries

### 4.1 Threshold and planner

- Threshold: **1 GiB** = `1 << 30` = `1073741824` bytes
- Each file’s estimated packed size: `sizeBytes + 128`
- Algorithm: **first-fit-decreasing**
  1. Sort files by `sizeBytes` descending
  2. Place each file in the first existing bin where `binSize + need <= 1 GiB`
  3. Otherwise start a new bin
- Always emit **at least one** ZIP part. A metadata-only library with no attachments still writes an **empty ZIP** (valid)

A single file whose `sizeBytes + 128` exceeds 1 GiB still occupies its own part (the planner opens a new bin; it does not split one file across ZIPs).

The 1 GiB figure is an **estimate** used for planning. Actual ZIP size can differ slightly. Control-file `sizeBytes` is the real file length after writing.

### 4.2 Compression

ZIP method **STORE** (no compression) for already-compressed extensions:

`mp3`, `m4a`, `aac`, `wav`, `flac`, `ogg`, `opus`, `pdf`, `jpg`, `jpeg`, `png`, `webp`, `heic`, `heif`, `zip`, `7z`, `gz`

Everything else uses **DEFLATE** (including `.mp4`, `.json` sidecars, `.musicxml`, `.xml`, `.mscx`).

`.m4a` soundtracks are STORE. `.mp4` picture files are DEFLATE.

### 4.3 ZIP paths

- Use `/` only
- Must start with `attachments/`
- No `..` segments
- No absolute paths

---

## 5. formatVersion

Computed from the **song** attachment list in `manifest.json`:

- If any song attachment has `"type": "video"` → **2**
- Otherwise → **1**

Pending inbox video rows do not by themselves define the formatVersion rule above; the check walks `songs.*.attachments`. Still pack video files only in a v2 bundle.

---

## 6. Library fingerprint (export dedup)

ReperDo may skip rewriting a bundle when the fingerprint matches the newest bundle in the target folder. Packs should still write a correct fingerprint.

Algorithm (`reperdo-fingerprint-v1`):

1. `scopeKey` from `attachmentScope`:
   - `kind|manualMode|autoTier|includeVisual|audioScope|includePdfAnnotationSidecars`
   - append `|video` only when `includeVideo` is true
   - booleans are the strings `true` / `false` from the JSON truth test (`== true`)
   - missing `kind` defaults to `manual`; missing `audioScope` defaults to `none`
2. For each packed attachment file, a line: `path|sizeBytes|contentSha256` (content hash of the **attachment file**, not the ZIP)
3. Sort those lines
4. Canonical manifest: recursively sort object keys, then compact JSON (no extra spaces), UTF-8
5. Build lines joined by `\n`:
   - `reperdo-fingerprint-v1`
   - `scope=<scopeKey>`
   - each attachment line
   - `manifest=<sha256 of canonical manifest utf8>`
6. Fingerprint = SHA-256 hex of that UTF-8 text

---

## 7. Replace vs Merge

After the user picks files, ReperDo asks for one of:

| Choice | Effect |
| --- | --- |
| **Replace** | Deletes local `attachments/` first, then writes the backup library over the current library |
| **Merge** | Keeps the current library and merges incoming songs, playlists, and sets using the device’s import conflict settings |
| **Merge (metadata only)** | Merge playlists/sets/vocab; for matching songs, only card fields (metadata, YouTube, favorites, transpose, practice playback, metronome). Lyrics, chords, and attachment files stay local |

**Replace** is destructive for the library currently on the device. Prefer **Merge** if the phone already has songs you want to keep.

Merge copies incoming attachment files through a staging folder so the live library is not overwritten before the merge finishes.

### 7.1 Free library cap

- Free user-song cap: **12** (inclusive)
- Sample songs do not count
- **Replace:** refused when incoming user-song count is greater than 12, unless ReperDo Full is unlocked (the app may try a store restore first)
- **Merge:** refused when the number of **added** user songs would push the library over the remaining free slots
- License / purchase state is **not** in the backup. On a new phone, restore purchases or redeem access **first**, then restore a library larger than 12 user songs

---

## 8. Integrity checks at import

1. Control file JSON parses and `format` is `reperdo-backup`
2. `formatVersion` ≤ 2
3. `manifest.json` exists; length equals `manifest.sizeBytes`; SHA-256 equals `manifest.sha256`
4. Each listed part exists (or hash-matches a ZIP in the folder); length and SHA-256 match
5. Free-tier preflight
6. Extract attachments whose ZIP names start with `attachments/`
7. Apply `manifest.json` with Replace or Merge

A checksum mismatch means the bytes changed or the copy is corrupt. A size mismatch often means a truncated copy. See [IMPORT.md](IMPORT.md).

---

## 9. What import does **not** do

- Does not transcode MP3, M4A, PDF, images, MusicXML, or video
- Does not convert Word/Pages into scores
- Does not read CSV as a full-library backup
- Does not restore the ReperDo Full license from the backup

Prepare media first ([MEDIA.md](MEDIA.md)), then pack, then import.

---

## 10. JSON Schema

- Control file: [schemas/backup.reperdobackup.schema.json](schemas/backup.reperdobackup.schema.json)
- Minimal manifest: [schemas/manifest.schema.json](schemas/manifest.schema.json)

Schemas catch shape errors. They do not replace hash checks or ID resolution.

---

## 11. Compatibility summary

| Input | Import |
| --- | --- |
| Current folder with `backup.reperdobackup` | Yes |
| Folder with legacy `.reperdobackup` | Yes |
| Legacy `.zip` with inner `manifest.json` | Yes |
| ZIP parts only, no control file | Incomplete bundle |
| `formatVersion` 3 or higher | Refused until the app is updated |
| CSV | Separate in-app song import; not a backup bundle |

New generators should write formatVersion 1 or 2, `backup.reperdobackup`, folder-level `manifest.json`, and attachment-only ZIP part(s).
