# Media standards

ReperDo restore **copies attachment bytes as stored**. Import does **not** transcode, remux, or rewrite codecs. Convert files on the laptop **before** packing.

In-app pickers may convert some sources when you add them **inside** ReperDo (for example practice video encode, or HEIC photos). A backup import skips that path.

## Scores (PDF and images)

Prefer:

- PDF
- JPEG (`.jpg` / `.jpeg`)
- PNG

ReperDo can store HEIC/HEIF images, but PDF/JPEG/PNG are the portable choice. Convert HEIC on the laptop:

```bash
ffmpeg -i score.heic score.jpg
# or, on macOS:
sips -s format jpeg score.heic --out score.jpg
```

Word and Pages files are **not** attachment types. Export scores to PDF. Put lyrics in `song.lyrics`.

## Notation files

Stored score extensions:

- `.musicxml`
- `.xml`
- `.mxl` (compressed MusicXML)
- `.mscx` (MuseScore)
- `.mscz` (compressed MuseScore)

Attachment `type` is `musicXml` for this family. Keep the original extension on `relativePath`.

## Reference audio

In-app reference-audio pickers accept:

- `.mp3`
- `.m4a`

Prefer those two. Convert other audio first:

```bash
# WAV/FLAC/OGG → M4A (AAC-LC)
ffmpeg -i track.wav -c:a aac -b:a 192k -ar 44100 -ac 2 track.m4a

# Already MP3: copy only if it is a real MP3 the phone can play
ffmpeg -i track.mp3 -c:a copy track.repack.mp3
```

Practice recordings created inside ReperDo may also be `.m4a` with `audioSource` set. Laptop packs of downloaded tracks should use `audioSource`: `"imported"`.

## Practice video (formatVersion 2)

ReperDo stores **two** files per practice video:

1. Muted H.264 `.mp4` (picture clock)
2. Sibling AAC soundtrack `<attachmentId>.soundtrack.m4a`

Playback uses the `.m4a`. The video screen follows that soundtrack.

### Output profile

Match the in-app encode profile:

| Knob | Value |
| --- | --- |
| Picture container | MP4, `moov` at the front (`+faststart`) |
| Picture codec | H.264, High profile when available, else Main, 4:2:0 |
| Size | Long edge **720 px**. Do not upscale. Even width and height. Portrait stays portrait |
| Rotation | Bake rotation into pixels (no leftover display matrix) |
| Frame rate | Cap **30**. Keep 24 or 25 when the source is lower. 50/60 becomes 30 |
| Picture bitrate | About **2.0 Mbps** |
| Stored `.mp4` audio | **None** (muted file) |
| Soundtrack | AAC-LC, **128 kbps**, stereo, **44.1 kHz**, `.m4a` |
| Extra tracks | Drop |

In-app **import** (not backup restore) can open `.mp4`, `.mov`, `.m4v`, `.3gp`, `.3gpp`. Rejected containers include `.mkv`, `.webm`, `.avi`, `.wmv`, `.flv`. Backup restore does not run that importer; pack the stored profile above.

Default in-app duration cap is 20 minutes (hard max 60). Laptop packs should stay within the same practical limits so the phone can play and store the clip.

### ffmpeg: muted MP4 + sibling M4A

Replace `IN` with the source path. This scales the long edge to at most 720, bakes rotation, caps fps at 30, writes a muted MP4, then writes the soundtrack.

```bash
# 1) Probe
ffprobe -hide_banner IN

# 2) Muted H.264 MP4, long edge 720, <=30 fps, rotation baked by ffmpeg autorotate, faststart
ffmpeg -i IN -an \
  -vf "scale='if(gt(iw,ih),min(720,iw),-2)':'if(gt(ih,iw),min(720,ih),-2)',fps=30" \
  -c:v libx264 -profile:v high -pix_fmt yuv420p -b:v 2000k -maxrate 2500k -bufsize 4000k \
  -movflags +faststart \
  ATTACHMENT_ID.mp4

# If the source is already <=30 fps and you want to keep 24/25:
# drop the fps=30 filter and add -r 24 or -r 25 after checking the source.

# 3) Sibling soundtrack (always write this, even if the source had no audio: use silence)
ffmpeg -i IN -vn -c:a aac -b:a 128k -ar 44100 -ac 2 ATTACHMENT_ID.soundtrack.m4a
```

If the source has no audio, generate a silent soundtrack of the same duration:

```bash
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 ATTACHMENT_ID.mp4)
ffmpeg -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=44100 -t "$DUR" \
  -c:a aac -b:a 128k ATTACHMENT_ID.soundtrack.m4a
```

Even dimensions: the `scale=...:-2` form keeps the free edge even.

Do **not** pack `.mkv` / `.webm` as the stored `relativePath`. Convert first.

## Photos of scores

Bake EXIF orientation, prefer JPEG or PNG, and keep resolution readable on a tablet without packing camera originals if a smaller JPEG is enough.

```bash
ffmpeg -i photo.heic -vf "scale='min(2048,iw)':-2" -q:v 3 score.jpg
```

## Checklist before packing

- [ ] Every `relativePath` file exists in the work folder
- [ ] Audio is `.mp3` or `.m4a`
- [ ] Scores are PDF, JPEG, or PNG (or a stored notation extension)
- [ ] Each video has a muted `.mp4` **and** `<id>.soundtrack.m4a`
- [ ] Video bundle uses formatVersion 2
- [ ] No Word/Pages as attachments
- [ ] You have the rights to every file you pack
