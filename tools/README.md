# Reference tools

Python 3 standard library only. No third-party packages.

## Work folder

```text
work/
  library.json
  attachments/
    <songId>/
      <attachmentId>.pdf
      …
```

`library.json` is the future `manifest.json` payload: at least `songs` (map), and optionally `playlists` and `songSets`.

Each attachment `relativePath` is resolved under the work folder. Missing files are an error (the app writer skips missing files; this packer refuses so a laptop pack is complete).

## Pack

```bash
python3 tools/reperdo_pack.py work --out dist
```

Writes `dist/reperdo-backup-<utc>/` with:

- `backup.reperdobackup`
- `manifest.json`
- one ZIP, or `-001-of-00N.zip` parts when the 1 GiB planner splits

Options:

- `--bundle-name NAME` override the folder name
- `--include-video` force `attachmentScope.includeVideo` (auto-detected from song rows)

## Validate

```bash
python3 tools/validate_bundle.py dist/reperdo-backup-…
```

Checks control JSON, whole-file SHA-256, sizes, ZIP paths, song map keys, video soundtrack paths, and playlist/set id resolution.

## CSV → library.json

```bash
python3 tools/csv_to_library.py songs.csv --out work/library.json
```

Uses the same columns and placeholders as ReperDo CSV import. Does not attach media.

## Rebuild examples

From the repo root, after generating tiny media if needed:

```bash
python3 tools/build_examples.py
```
