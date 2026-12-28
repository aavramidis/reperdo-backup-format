#!/usr/bin/env python3
"""Rebuild tiny example bundles under examples/."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
PACK = ROOT / "tools" / "reperdo_pack.py"

SONG_META = "11111111-1111-4111-8111-111111111111"
SONG_SCORE = "22222222-2222-4222-8222-222222222222"
SONG_VIDEO = "33333333-3333-4333-8333-333333333333"
ATT_PDF = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
ATT_MP3 = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
ATT_VID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
SET_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
PLAYLIST_ID = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"


def write_minimal_pdf(path: Path) -> None:
    # One-page PDF with a short original line of text. Public fixture, not a score edition.
    content = b"""BT /F1 18 Tf 72 720 Td (North Wind Reel - practice chart) Tj ET"""
    objects = []
    objects.append(b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n")
    objects.append(b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n")
    objects.append(
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n"
    )
    objects.append(
        b"4 0 obj<< /Length %d >>stream\n" % len(content) + content + b"\nendstream\nendobj\n"
    )
    objects.append(b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n")
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref = len(out)
    out.extend(b"xref\n0 6\n")
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(b"trailer<< /Size 6 /Root 1 0 R >>\nstartxref\n")
    out.extend(str(xref).encode("ascii") + b"\n%%EOF\n")
    path.write_bytes(bytes(out))


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def write_mp3(path: Path) -> None:
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=0.4",
            "-c:a",
            "libmp3lame",
            "-q:a",
            "9",
            str(path),
        ]
    )


def write_video_pair(mp4: Path, m4a: Path) -> None:
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x223344:s=320x240:d=1:r=24",
            "-an",
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-pix_fmt",
            "yuv420p",
            "-b:v",
            "200k",
            "-movflags",
            "+faststart",
            str(mp4),
        ]
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t",
            "1",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(m4a),
        ]
    )


def pack(work: Path, dest_parent: Path, bundle_name: str) -> Path:
    if dest_parent.exists():
        shutil.rmtree(dest_parent)
    dest_parent.mkdir(parents=True)
    subprocess.run(
        [
            sys.executable,
            str(PACK),
            str(work),
            "--out",
            str(dest_parent),
            "--bundle-name",
            bundle_name,
        ],
        check=True,
    )
    return dest_parent / bundle_name


def metadata_only(tmp: Path) -> None:
    work = tmp / "meta"
    work.mkdir()
    library = {
        "songs": {
            SONG_META: {
                "id": SONG_META,
                "title": "North Wind Reel",
                "lyrics": "North wind, carry the tune\nOver the hill by the moon",
                "chordSections": [{"name": "Tune", "chordText": "G C G D"}],
                "attachments": [],
                "isFavorite": False,
                "transposeSemitones": 0,
                "practicePitchSemitones": 0,
                "practiceTimeStretchPercent": 100,
                "practiceTransposeLinkedToChords": False,
                "metadata": {
                    "type": "Reel",
                    "artist": "Example",
                    "keySignature": "G",
                    "timeSignature": "4/4",
                    "composer": "Public fixture",
                },
            }
        },
        "playlists": [
            {
                "id": PLAYLIST_ID,
                "name": "Laptop practice",
                "isFavorite": False,
                "entries": [{"type": "song", "id": SONG_META}],
            }
        ],
        "songSets": {},
        "songTypes": ["Reel"],
    }
    (work / "library.json").write_text(json.dumps(library, indent=2) + "\n", encoding="utf-8")
    pack(work, EXAMPLES / "metadata-only", "reperdo-backup-example-metadata")


def pdf_and_mp3(tmp: Path) -> None:
    work = tmp / "score"
    att_dir = work / "attachments" / SONG_SCORE
    att_dir.mkdir(parents=True)
    write_minimal_pdf(att_dir / f"{ATT_PDF}.pdf")
    write_mp3(att_dir / f"{ATT_MP3}.mp3")
    library = {
        "songs": {
            SONG_SCORE: {
                "id": SONG_SCORE,
                "title": "Harbor Lantern",
                "lyrics": "Harbor lantern, hold the dark\nGuide the small boat to the quay",
                "chordSections": [
                    {"name": "Verse", "chordText": "Am F C G"},
                    {"name": "Chorus", "chordText": "C G Am F"},
                ],
                "attachments": [
                    {
                        "id": ATT_PDF,
                        "relativePath": f"attachments/{SONG_SCORE}/{ATT_PDF}.pdf",
                        "type": "pdf",
                        "displayName": "harbor-lantern-chart.pdf",
                    },
                    {
                        "id": ATT_MP3,
                        "relativePath": f"attachments/{SONG_SCORE}/{ATT_MP3}.mp3",
                        "type": "audio",
                        "displayName": "harbor-lantern-ref.mp3",
                        "audioSource": "imported",
                    },
                ],
                "isFavorite": True,
                "transposeSemitones": 0,
                "practicePitchSemitones": 0,
                "practiceTimeStretchPercent": 100,
                "practiceTransposeLinkedToChords": False,
                "stageScoreAttachmentId": ATT_PDF,
                "metadata": {
                    "type": "Ballad",
                    "keySignature": "Am",
                    "timeSignature": "3/4",
                },
            }
        },
        "playlists": [],
        "songSets": {
            SET_ID: {
                "id": SET_ID,
                "title": "One-song set",
                "songIds": [SONG_SCORE],
                "isFavorite": False,
            }
        },
        "songTypes": ["Ballad"],
    }
    (work / "library.json").write_text(json.dumps(library, indent=2) + "\n", encoding="utf-8")
    pack(work, EXAMPLES / "pdf-and-mp3", "reperdo-backup-example-pdf-mp3")


def video_bundle(tmp: Path) -> None:
    work = tmp / "video"
    att_dir = work / "attachments" / SONG_VIDEO
    att_dir.mkdir(parents=True)
    write_video_pair(att_dir / f"{ATT_VID}.mp4", att_dir / f"{ATT_VID}.soundtrack.m4a")
    library = {
        "songs": {
            SONG_VIDEO: {
                "id": SONG_VIDEO,
                "title": "Quiet Hands Study",
                "lyrics": "Count the quiet hands\nOne and two and three",
                "chordSections": [],
                "attachments": [
                    {
                        "id": ATT_VID,
                        "relativePath": f"attachments/{SONG_VIDEO}/{ATT_VID}.mp4",
                        "type": "video",
                        "displayName": "quiet-hands-study.mp4",
                        "soundtrackRelativePath": f"attachments/{SONG_VIDEO}/{ATT_VID}.soundtrack.m4a",
                    }
                ],
                "isFavorite": False,
                "transposeSemitones": 0,
                "practicePitchSemitones": 0,
                "practiceTimeStretchPercent": 100,
                "practiceTransposeLinkedToChords": False,
                "metadata": {"type": "Study", "timeSignature": "4/4"},
            }
        },
        "playlists": [],
        "songSets": {},
        "songTypes": ["Study"],
    }
    (work / "library.json").write_text(json.dumps(library, indent=2) + "\n", encoding="utf-8")
    pack(work, EXAMPLES / "video", "reperdo-backup-example-video")


def legacy_zip(tmp: Path) -> None:
    dest = EXAMPLES / "legacy-zip"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    work = tmp / "legacy"
    att_dir = work / "attachments" / SONG_META
    att_dir.mkdir(parents=True)
    write_minimal_pdf(att_dir / f"{ATT_PDF}.pdf")
    manifest = {
        "songs": {
            SONG_META: {
                "id": SONG_META,
                "title": "North Wind Reel",
                "lyrics": "North wind, carry the tune\nOver the hill by the moon",
                "chordSections": [{"name": "Tune", "chordText": "G C G D"}],
                "attachments": [
                    {
                        "id": ATT_PDF,
                        "relativePath": f"attachments/{SONG_META}/{ATT_PDF}.pdf",
                        "type": "pdf",
                    }
                ],
                "isFavorite": False,
                "transposeSemitones": 0,
                "practicePitchSemitones": 0,
                "practiceTimeStretchPercent": 100,
                "practiceTransposeLinkedToChords": False,
            }
        },
        "playlists": [],
        "songSets": {},
    }
    zip_path = dest / "reperdo-backup-legacy-example.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr(
            "manifest.json",
            json.dumps(manifest, indent=2) + "\n",
            compress_type=zipfile.ZIP_DEFLATED,
        )
        archive.write(
            att_dir / f"{ATT_PDF}.pdf",
            arcname=f"attachments/{SONG_META}/{ATT_PDF}.pdf",
            compress_type=zipfile.ZIP_STORED,
        )


def main() -> None:
    tmp = EXAMPLES / ".build"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    try:
        metadata_only(tmp)
        pdf_and_mp3(tmp)
        video_bundle(tmp)
        legacy_zip(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("examples rebuilt")


if __name__ == "__main__":
    main()
