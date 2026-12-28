# Restore a backup in ReperDo

Import entry point: **Settings → Data & backup → Import backup**.

The app subtitle: restore from `backup.reperdobackup` (with `manifest.json` and all ZIP parts in the same folder) or a legacy `.zip`. After you pick, choose **Replace**, **Merge**, or **Merge (metadata only)**.

## Before you start

- Keep the phone charged and leave free space: assembling a pick can need about as much free space as the backup itself.
- Unlock **ReperDo Full** first if the backup has more than **12 user songs** and this is a free library.
- If the phone already has songs you care about, export a backup of the phone **before** using Replace.
- Convert media on the laptop first. Restore does not transcode.

## iPhone / iPad

### Preferred: pick every file together

1. Copy the **whole** `reperdo-backup-…` folder onto the device (AirDrop, Files, USB, or a cloud folder that is fully downloaded).
2. In ReperDo: **Settings → Data & backup → Import backup**.
3. Select **all** of these in the same folder:
   - `backup.reperdobackup`
   - `manifest.json`
   - every `.zip` part
4. Choose Replace or Merge.

The picker allows multiple files. Selecting only the control file is not enough when ZIP parts live beside it.

### iCloud / Files with no local path

If one or more selected files have **no local path** (common with cloud-only iCloud items):

1. Download or copy the **whole** export folder.
2. Put that folder into **`ReperDo/manual-backups/`** (Finder File Sharing, or the Files app).
3. In ReperDo open **Settings → Data & backup → Backups & cloud sync** (listed even when cloud upload is off).
4. Use **Import this backup** on that folder.

Assembling a Files pick may copy parts into `manual-backups` first. Large backups need free space for that copy.

### Verify errors

| Result | Meaning |
| --- | --- |
| File not found | That part was not in the folder / not selected |
| Wrong size | Truncated copy (often disk full). Free space and copy again |
| Checksum mismatch | File is present and the right length, but bytes differ. Re-copy the folder |

**Restore partial** keeps titles, lyrics, chords, playlists, and song sets, and **drops attachments from the failed parts**. Cancel if you need the audio and scores.

Nearby / peer transfer is capped (512 MB) and is not a substitute for a multi-gigabyte restore.

## Android

1. Copy the whole bundle folder onto the device (USB, Files, or a fully downloaded cloud folder).
2. **Settings → Data & backup → Import backup**.
3. Select `backup.reperdobackup`, `manifest.json`, and every ZIP part together.
4. Choose Replace or Merge.

If the system picker cannot see app-private storage, copy the folder to a shared location the picker can open (Downloads or Documents), then pick every file.

Manual exports created **on the device** live under the app documents tree `ReperDo/manual-backups/`. **Backups & cloud sync → Import this backup** restores a bundle that is already there.

## Replace, Merge, Merge (metadata only)

| Choice | Use when |
| --- | --- |
| **Replace** | This device should become the backup. Local attachments are deleted first |
| **Merge** | The phone already has a library you want to keep. Safer default if unsure |
| **Merge (metadata only)** | You want titles/metadata updates without replacing local lyrics, chords, or files |

Replace is the right choice for a **new** phone with an empty user library. Merge is the right choice when the phone already has songs.

## Free library: 12 user songs

- Cap: **12 user songs** on the free library. Sample songs do not count.
- **Replace** with more than 12 user songs is **refused** until ReperDo Full is unlocked.
- **Merge** is refused when added user songs would exceed the remaining free slots.
- The license is **not** in the backup. On a new phone: restore purchases or redeem access, **then** restore a large library.

Settings → About shows the license and `n of 12 user songs` (or unlimited).

## After import

- Open a song and confirm lyrics, chords, PDF/audio/video attachments.
- Open playlists and song sets and confirm entries resolve.
- If a video is silent, the sibling `.soundtrack.m4a` was missing or not packed.
- If a score is missing, check that the ZIP part containing that path was imported and that `relativePath` starts with `attachments/`.

## What not to import as a full backup

- A bare CSV (use **Import songs from CSV** only for titles/lyrics/chords/playlists)
- A single ZIP part from a multi-part bundle
- Word or Pages files renamed to `.zip`
- Media that still needs transcoding
