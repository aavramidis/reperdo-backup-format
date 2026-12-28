# ReperDo backup format

Public interchange specification for a **ReperDo full-library backup**. ReperDo is a closed-source, local-first Flutter app for iOS and Android. Musicians keep songs (lyrics, chords, metadata), playlists, song sets, scores, reference audio, and practice videos on device. Full-library backup and restore is the supported way to move a whole library.

This repository documents the **file and folder format** that ReperDo **Settings → Import backup** accepts. It is not the ReperDo app, and it does not contain app source, signing material, offer codes, sample libraries, or copyrighted repertoire.

**Format pin:** this spec describes ReperDo backup `format` `"reperdo-backup"`, **formatVersion 1** (no practice video) and **formatVersion 2** (any song attachment of type `video`). See [VERSION](VERSION) and [CHANGELOG.md](CHANGELOG.md).

Restore copies attachment bytes **as stored**. ReperDo does **not** transcode on import. Convert media to the standards in [MEDIA.md](MEDIA.md) before packing.

In-app CSV import can create songs and playlists. It **cannot** attach PDFs, audio, or video. A laptop workflow should end in a restoreable backup bundle, not only a CSV.

## Who this is for

- A musician preparing a library on a laptop, then restoring it on a phone or tablet.
- An agent or script that gathers Excel/CSV, Word/lyrics, MP3/M4A, video, PDF, MusicXML, and photos, then writes a bundle ReperDo can import.

## End-to-end workflow

1. **Gather** repertoire outside ReperDo. See [SOURCES.md](SOURCES.md).
2. **Convert** media to ReperDo standards. See [MEDIA.md](MEDIA.md).
3. **Pack** one bundle folder, or a multi-part bundle when packed attachments exceed 1 GiB. See [SPEC.md](SPEC.md) and `tools/`.
4. **Restore** in ReperDo with **Settings → Import backup** (**Replace** or **Merge**). See [IMPORT.md](IMPORT.md).

## Current bundle (prefer this)

A typical single-part backup looks like:

```text
reperdo-backup-20261228-151200/
  backup.reperdobackup          # visible control file; import entry point
  manifest.json                 # library payload; not inside the ZIP parts
  reperdo-backup-20261228-151200.zip   # attachments only
```

When packed attachments need more than one ZIP part (1 GiB estimate threshold):

```text
reperdo-backup-20261228-151200/
  backup.reperdobackup
  manifest.json
  reperdo-backup-20261228-151200-001-of-002.zip
  reperdo-backup-20261228-151200-002-of-002.zip
```

Pick **every** file in that folder together when using **Import backup**. The control file is the import entry point; the ZIP parts hold attachments only.

Legacy single `.zip` files that contain `manifest.json` plus `attachments/` are still importable. New packs should write the current bundle.

## Restore in one minute

1. Copy the whole bundle folder onto the device (Files, Finder File Sharing, or a local disk copy).
2. Open ReperDo → **Settings** → **Data & backup** → **Import backup**.
3. Select **all** of: `backup.reperdobackup`, `manifest.json`, and every `.zip` part.
4. Choose **Replace**, **Merge**, or **Merge (metadata only)**.
5. If iCloud/Files gives no local path, copy the folder into `ReperDo/manual-backups` and use **Backups & cloud sync → Import this backup**.

**Replace** deletes the local library attachments first, then writes the backup. **Merge** is safer if the phone already has a library.

A **free** library refuses **Replace** when the backup would install more than **12 user songs**, until ReperDo Full is unlocked. The license is **not** stored in the backup. Sample songs do not count toward the cap. See [IMPORT.md](IMPORT.md).

## Repository map

| Path | Purpose |
| --- | --- |
| [SPEC.md](SPEC.md) | Full format: layout, control JSON, manifest, IDs, paths, checksums, split, formatVersion, Replace vs Merge |
| [schemas/](schemas/) | JSON Schema for `backup.reperdobackup` and a minimal `manifest.json` |
| [MEDIA.md](MEDIA.md) | Required codecs/containers and ffmpeg commands |
| [SOURCES.md](SOURCES.md) | Excel/CSV, Word/lyrics, downloaded audio/video, PDFs, MusicXML |
| [IMPORT.md](IMPORT.md) | Restore on iPhone/Android, iOS Files pitfalls, free-tier cap |
| [examples/](examples/) | Tiny valid fixtures (original short songs) |
| [tools/](tools/) | Reference packer CLI (hashes, ZIP policy, 1 GiB split) |
| [VERSION](VERSION) | Which formatVersion this spec describes |
| [CHANGELOG.md](CHANGELOG.md) | Spec history |

## Pack a work folder

```bash
python3 tools/reperdo_pack.py path/to/work-folder --out path/to/output-parent
python3 tools/validate_bundle.py path/to/output-parent/reperdo-backup-…
```

Work-folder layout is documented in [tools/README.md](tools/README.md). The packer writes `backup.reperdobackup`, `manifest.json`, and ZIP part(s) with SHA-256 of each whole file.

## Examples

Tiny original fixtures live under [examples/](examples/). They use short original lyrics. Do not add copyrighted songs to this repository.

## License

Documentation and tools in this repository are released under the [MIT License](LICENSE). That license covers this spec and the reference packer. It does **not** license the ReperDo app, the ReperDo name as a product mark, or any repertoire you pack yourself. You are responsible for the rights to songs, scores, recordings, and videos you put in a backup.

## What this repo will not contain

- ReperDo application source
- App signing documents, store credentials, or offer codes
- Private sample libraries
- Copyrighted repertoire

If a packed backup fails import, re-copy the folder and check hashes with `tools/validate_bundle.py` before restoring again.
