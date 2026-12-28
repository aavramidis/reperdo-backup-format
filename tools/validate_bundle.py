#!/usr/bin/env python3
"""Validate a ReperDo backup bundle folder."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

CONTROL_NAMES = ("backup.reperdobackup", ".reperdobackup")
FORMAT_ID = "reperdo-backup"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(256 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def find_control(bundle: Path) -> Path:
    for name in CONTROL_NAMES:
        candidate = bundle / name
        if candidate.is_file():
            return candidate
    fail(f"no control file in {bundle}")
    raise AssertionError


def validate(bundle: Path) -> None:
    if not bundle.is_dir():
        fail(f"not a directory: {bundle}")
    control_path = find_control(bundle)
    try:
        control = json.loads(control_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"control JSON: {exc}")
    if not isinstance(control, dict):
        fail("control file must be a JSON object")
    if control.get("format") != FORMAT_ID:
        fail(f"format must be {FORMAT_ID}")
    version = control.get("formatVersion")
    if not isinstance(version, int) or version < 1:
        fail("formatVersion missing")
    if version > 2:
        fail(f"formatVersion {version} is newer than this spec (2)")

    manifest_info = control.get("manifest") or {}
    manifest_name = manifest_info.get("fileName") or "manifest.json"
    manifest_path = bundle / manifest_name
    if not manifest_path.is_file():
        fail(f"missing {manifest_name}")
    manifest_bytes = manifest_path.read_bytes()
    if manifest_info.get("sizeBytes") != len(manifest_bytes):
        fail("manifest sizeBytes mismatch")
    expected_manifest_sha = str(manifest_info.get("sha256") or "").lower()
    actual_manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    if expected_manifest_sha != actual_manifest_sha:
        fail("manifest sha256 mismatch")

    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"manifest JSON: {exc}")
    songs = manifest.get("songs")
    if not isinstance(songs, dict):
        fail("manifest.songs must be a map")

    has_video = False
    song_ids = set()
    for key, song in songs.items():
        if not isinstance(song, dict):
            fail(f"song {key!r} is not an object")
        if song.get("id") != key:
            fail(f"songs map key {key!r} != song.id {song.get('id')!r}")
        song_ids.add(key)
        for att in song.get("attachments") or []:
            if not isinstance(att, dict):
                continue
            rel = str(att.get("relativePath") or "").replace("\\", "/")
            if rel and not rel.startswith("attachments/"):
                fail(f"relativePath must start with attachments/: {rel}")
            if att.get("type") == "video":
                has_video = True
                soundtrack = str(att.get("soundtrackRelativePath") or "").replace("\\", "/")
                if not soundtrack.startswith("attachments/"):
                    fail(f"video {att.get('id')} missing soundtrackRelativePath")
    if has_video and version != 2:
        fail("video attachments require formatVersion 2")
    if not has_video and version not in (1, 2):
        fail("unexpected formatVersion")

    song_sets = manifest.get("songSets") or {}
    if not isinstance(song_sets, dict):
        fail("songSets must be a map when present")
    set_ids = set()
    for key, song_set in song_sets.items():
        if not isinstance(song_set, dict):
            fail(f"song set {key!r} is not an object")
        set_id = song_set.get("id") or key
        set_ids.add(set_id)
        if song_set.get("id") and song_set.get("id") != key:
            fail(f"songSets map key {key!r} != id {song_set.get('id')!r}")
        for song_id in song_set.get("songIds") or []:
            if song_id not in song_ids:
                fail(f"song set {set_id} references missing song {song_id}")

    for playlist in manifest.get("playlists") or []:
        if not isinstance(playlist, dict):
            fail("playlist is not an object")
        entries = playlist.get("entries")
        if entries is None and playlist.get("songIds"):
            for song_id in playlist.get("songIds") or []:
                if song_id not in song_ids:
                    fail(f"playlist {playlist.get('id')} references missing song {song_id}")
            continue
        for entry in entries or []:
            if not isinstance(entry, dict):
                continue
            kind = entry.get("type") or "song"
            ref = entry.get("id")
            if kind == "song" and ref not in song_ids:
                fail(f"playlist {playlist.get('id')} references missing song {ref}")
            if kind == "songSet" and ref not in set_ids:
                fail(f"playlist {playlist.get('id')} references missing song set {ref}")
            if kind == "section" and not str(entry.get("title") or "").strip():
                fail(f"playlist {playlist.get('id')} has a blank section title")

    parts = control.get("parts")
    if not isinstance(parts, list) or not parts:
        fail("parts must be a non-empty list")
    if control.get("totalParts") != len(parts):
        fail("totalParts does not match parts.length")

    packed: set[str] = set()
    for part in parts:
        name = part.get("fileName")
        zip_path = bundle / name
        if not zip_path.is_file():
            fail(f"missing part {name}")
        length = zip_path.stat().st_size
        if part.get("sizeBytes") != length:
            fail(f"size mismatch for {name}")
        digest = sha256_file(zip_path)
        if str(part.get("sha256") or "").lower() != digest:
            fail(f"sha256 mismatch for {name}")
        with zipfile.ZipFile(zip_path) as archive:
            for info in archive.infolist():
                entry = info.filename.replace("\\", "/")
                if entry.endswith("/"):
                    continue
                if not entry.startswith("attachments/"):
                    fail(f"{name} entry does not start with attachments/: {entry}")
                packed.add(entry)
        for rel in part.get("attachments") or []:
            packed.add(str(rel).replace("\\", "/"))

    for key, song in songs.items():
        for att in song.get("attachments") or []:
            if not isinstance(att, dict):
                continue
            rel = str(att.get("relativePath") or "").replace("\\", "/")
            if rel and rel not in packed:
                fail(f"attachment not packed: {rel}")
            if att.get("type") == "video":
                soundtrack = str(att.get("soundtrackRelativePath") or "").replace("\\", "/")
                if soundtrack not in packed:
                    fail(f"soundtrack not packed: {soundtrack}")

    print(f"OK {bundle}")
    print(f"  formatVersion {version}")
    print(f"  songs {len(songs)}")
    print(f"  parts {len(parts)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a ReperDo backup bundle")
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    validate(args.bundle.resolve())


if __name__ == "__main__":
    main()
