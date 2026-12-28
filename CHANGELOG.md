# Changelog

## 1.0.0 — 2026-12-28

Initial public spec for ReperDo full-library backups.

- Documents current bundle layout: `backup.reperdobackup`, folder-level `manifest.json`, attachment-only ZIP part(s)
- Pins format id `reperdo-backup`
- Pins formatVersion `1` (no video attachments) and `2` (any song attachment of type `video`)
- Documents 1 GiB first-fit-decreasing split, ZIP STORE vs DEFLATE policy, and whole-file lowercase SHA-256
- Documents Replace vs Merge, iOS Files pitfalls, and the free-library cap of 12 user songs
- Ships JSON Schema, media/source/import guides, tiny original fixtures, and a reference packer
