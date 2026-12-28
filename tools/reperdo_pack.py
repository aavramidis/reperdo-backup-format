#!/usr/bin/env python3
"""Pack a work folder into a ReperDo backup bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

FORMAT_ID = "reperdo-backup"
FORMAT_VERSION = 2
FORMAT_VERSION_WITHOUT_VIDEO = 1
SHARD_THRESHOLD = 1 << 30
ZIP_ENTRY_OVERHEAD = 128
STORE_EXTENSIONS = {
    "mp3",
    "m4a",
    "aac",
    "wav",
    "flac",
    "ogg",
    "opus",
    "pdf",
    "jpg",
    "jpeg",
    "png",
    "webp",
    "heic",
    "heif",
    "zip",
    "7z",
    "gz",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(256 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def should_store(entry_name: str) -> bool:
    dot = entry_name.rfind(".")
    if dot < 0 or dot == len(entry_name) - 1:
        return False
    return entry_name[dot + 1 :].lower() in STORE_EXTENSIONS


def utc_stamp(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return now.strftime("%Y%m%dT%H%M%S") + f"{now.microsecond // 1000:03d}Z"


def plan_shards(files: list[tuple[str, int]]) -> list[list[str]]:
    if not files:
        return [[]]
    ordered = sorted(files, key=lambda item: item[1], reverse=True)
    bins: list[list[str]] = []
    sizes: list[int] = []
    for path, size in ordered:
        need = size + ZIP_ENTRY_OVERHEAD
        placed = False
        for index, current in enumerate(sizes):
            if current + need <= SHARD_THRESHOLD:
                bins[index].append(path)
                sizes[index] = current + need
                placed = True
                break
        if not placed:
            bins.append([path])
            sizes.append(need)
    return bins


def part_file_name(bundle_base: str, index: int, total: int) -> str:
    if total <= 1:
        return f"{bundle_base}.zip"
    pad = len(str(total))
    return f"{bundle_base}-{index:0{pad}d}-of-{total:0{pad}d}.zip"


def sort_value(value):
    if isinstance(value, dict):
        return {key: sort_value(value[key]) for key in sorted(value, key=str)}
    if isinstance(value, list):
        return [sort_value(item) for item in value]
    return value


def canonical_manifest_utf8(manifest: dict) -> bytes:
    return json.dumps(sort_value(manifest), separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def scope_key(scope: dict) -> str:
    kind = scope.get("kind") if isinstance(scope.get("kind"), str) else "manual"
    manual = scope.get("manualMode") if isinstance(scope.get("manualMode"), str) else ""
    tier = scope.get("autoTier") if isinstance(scope.get("autoTier"), str) else ""
    visual = scope.get("includeVisual") is True
    audio = scope.get("audioScope") if isinstance(scope.get("audioScope"), str) else "none"
    pdf = scope.get("includePdfAnnotationSidecars") is True
    video = scope.get("includeVideo") is True
    key = f"{kind}|{manual}|{tier}|{str(visual).lower()}|{audio}|{str(pdf).lower()}"
    if video:
        key += "|video"
    return key


def library_fingerprint(scope: dict, attachments: list[tuple[str, int, str]], manifest: dict) -> str:
    lines = [
        "reperdo-fingerprint-v1",
        f"scope={scope_key(scope)}",
    ]
    att_lines = [f"{path}|{size}|{digest}" for path, size, digest in attachments]
    att_lines.sort()
    lines.extend(att_lines)
    lines.append(f"manifest={sha256_bytes(canonical_manifest_utf8(manifest))}")
    return sha256_bytes("\n".join(lines).encode("utf-8"))


def is_audio_path(lower: str) -> bool:
    return lower.endswith((".mp3", ".m4a", ".aac", ".wav"))


def is_image_path(lower: str) -> bool:
    return lower.endswith((".jpg", ".jpeg", ".png", ".webp", ".heic"))


def is_musicxml_path(lower: str) -> bool:
    return lower.endswith((".musicxml", ".xml", ".mxl", ".mscx", ".mscz"))


def collect_paths_from_manifest(manifest: dict, include_sidecars: bool) -> list[str]:
    songs = manifest.get("songs")
    if not isinstance(songs, dict):
        raise SystemExit("library.json: songs must be an object/map")
    paths: list[str] = []
    seen: set[str] = set()

    def add(path: str) -> None:
        norm = path.replace("\\", "/")
        if norm not in seen:
            seen.add(norm)
            paths.append(norm)

    for key, song in songs.items():
        if not isinstance(song, dict):
            raise SystemExit(f"song {key!r} is not an object")
        song_id = song.get("id")
        if song_id != key:
            raise SystemExit(f"songs map key {key!r} must equal song.id {song_id!r}")
        attachments = song.get("attachments") or []
        if not isinstance(attachments, list):
            raise SystemExit(f"song {key!r}: attachments must be a list")
        for att in attachments:
            if not isinstance(att, dict):
                continue
            rel = att.get("relativePath")
            att_id = att.get("id")
            att_type = att.get("type")
            soundtrack = att.get("soundtrackRelativePath")
            if att_type == "video":
                if not isinstance(soundtrack, str) or not soundtrack:
                    raise SystemExit(f"video attachment {att_id!r} needs soundtrackRelativePath")
                add(soundtrack)
            if isinstance(rel, str) and rel:
                add(rel)
                if (
                    include_sidecars
                    and isinstance(att_id, str)
                    and att_id
                    and att_type in ("pdf", "image")
                ):
                    parent = str(Path(rel.replace("\\", "/")).parent).replace("\\", "/")
                    sidecar = f"{parent}/{att_id}.annotations.json"
                    add(sidecar)
                    if att_type == "pdf":
                        add(f"{parent}/{att_id}.bookmarks.json")
    return paths


def has_video(manifest: dict) -> bool:
    songs = manifest.get("songs")
    if not isinstance(songs, dict):
        return False
    for song in songs.values():
        if not isinstance(song, dict):
            continue
        for att in song.get("attachments") or []:
            if isinstance(att, dict) and att.get("type") == "video":
                return True
    return False


def library_summary(manifest: dict, packed: list[tuple[str, int]]) -> dict:
    songs = manifest.get("songs")
    song_sets = manifest.get("songSets")
    playlists = manifest.get("playlists")
    images = pdfs = audio = music_xml = 0
    total = 0
    for path, size in packed:
        total += size
        lower = path.lower()
        if lower.endswith(".pdf"):
            pdfs += 1
        elif is_musicxml_path(lower):
            music_xml += 1
        elif is_audio_path(lower):
            audio += 1
        elif is_image_path(lower):
            images += 1
    return {
        "songs": len(songs) if isinstance(songs, dict) else 0,
        "songSets": len(song_sets) if isinstance(song_sets, dict) else 0,
        "playlists": len(playlists) if isinstance(playlists, list) else 0,
        "attachments": {
            "images": images,
            "pdfs": pdfs,
            "audio": audio,
            "musicXml": music_xml,
        },
        "attachmentBytes": total,
    }


def write_zip(zip_path: Path, work: Path, relative_paths: list[str]) -> None:
    partial = zip_path.with_suffix(zip_path.suffix + ".partial")
    if partial.exists():
        partial.unlink()
    with zipfile.ZipFile(partial, "w") as archive:
        for rel in relative_paths:
            source = work / rel
            compress = zipfile.ZIP_STORED if should_store(rel) else zipfile.ZIP_DEFLATED
            archive.write(source, arcname=rel, compress_type=compress)
    if zip_path.exists():
        zip_path.unlink()
    partial.rename(zip_path)


def pack(work: Path, out_parent: Path, bundle_name: str | None, include_video_flag: bool) -> Path:
    library_path = work / "library.json"
    if not library_path.is_file():
        raise SystemExit(f"missing {library_path}")
    manifest = json.loads(library_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise SystemExit("library.json must be a JSON object")

    video = has_video(manifest)
    include_video = include_video_flag or video
    sidecars = True
    declared = collect_paths_from_manifest(manifest, include_sidecars=sidecars)

    packed_files: list[tuple[str, int, str]] = []
    for rel in declared:
        if not rel.startswith("attachments/"):
            raise SystemExit(f"path must start with attachments/: {rel}")
        if ".." in Path(rel).parts:
            raise SystemExit(f"invalid path: {rel}")
        source = work / rel
        if not source.is_file():
            # Sidecars are optional: skip if absent.
            if rel.endswith(".annotations.json") or rel.endswith(".bookmarks.json"):
                continue
            raise SystemExit(f"missing attachment file: {source}")
        packed_files.append((rel, source.stat().st_size, sha256_file(source)))

    stamp = utc_stamp()
    folder = bundle_name or f"reperdo-backup-{stamp}"
    bundle_dir = out_parent / folder
    if bundle_dir.exists():
        raise SystemExit(f"output already exists: {bundle_dir}")
    bundle_dir.mkdir(parents=True)

    if "playlists" not in manifest:
        manifest["playlists"] = []
    if "songSets" not in manifest:
        manifest["songSets"] = {}

    scope = {
        "kind": "manual",
        "manualMode": "all",
        "includeVisual": True,
        "audioScope": "both",
        "includePdfAnnotationSidecars": True,
        "includeVideo": include_video,
    }
    manifest["reperdoBackupContent"] = {
        "v": 1,
        "includeVisual": True,
        "audioScope": "both",
        "includePdfAnnotationSidecars": True,
        "includeVideo": include_video,
        "manual": True,
        "manualMode": "all",
    }

    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    manifest_path = bundle_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    manifest_sha = sha256_bytes(manifest_bytes)

    shard_input = [(path, size) for path, size, _digest in packed_files]
    bins = plan_shards(shard_input)
    total_parts = len(bins)
    part_manifests = []
    total_size = len(manifest_bytes)

    size_by_path = {path: size for path, size, _d in packed_files}

    for index, rels in enumerate(bins, start=1):
        name = part_file_name(folder, index, total_parts)
        zip_path = bundle_dir / name
        write_zip(zip_path, work, rels)
        digest = sha256_file(zip_path)
        length = zip_path.stat().st_size
        total_size += length
        part_manifests.append(
            {
                "index": index,
                "fileName": name,
                "sizeBytes": length,
                "sha256": digest,
                "attachments": sorted(rels),
            }
        )

    now = datetime.now(timezone.utc)
    created = now.strftime("%Y-%m-%dT%H:%M:%S") + f".{now.microsecond // 1000:03d}Z"
    bundle_id = f"{utc_stamp(now)}-{uuid.uuid4().hex[:4]}"
    fingerprint = library_fingerprint(scope, packed_files, manifest)
    control = {
        "format": FORMAT_ID,
        "formatVersion": FORMAT_VERSION if video else FORMAT_VERSION_WITHOUT_VIDEO,
        "bundleId": bundle_id,
        "createdAt": created,
        "appVersion": "0",
        "appBuild": "0",
        "platform": sys.platform,
        "deviceLabel": "reperdo-backup-format-packer",
        "attachmentScope": scope,
        "manifest": {
            "fileName": "manifest.json",
            "sizeBytes": len(manifest_bytes),
            "sha256": manifest_sha,
        },
        "libraryFingerprint": fingerprint,
        "totalSizeBytes": total_size,
        "totalParts": total_parts,
        "parts": part_manifests,
        "library": library_summary(manifest, [(p, size_by_path[p]) for p, _s, _d in packed_files]),
    }
    control_path = bundle_dir / "backup.reperdobackup"
    control_path.write_text(json.dumps(control, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return bundle_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Pack a ReperDo backup bundle")
    parser.add_argument("work", type=Path, help="Work folder with library.json and attachments/")
    parser.add_argument("--out", type=Path, required=True, help="Parent directory for the bundle folder")
    parser.add_argument("--bundle-name", help="Override bundle folder name")
    parser.add_argument("--include-video", action="store_true")
    args = parser.parse_args()
    work = args.work.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bundle = pack(work, out, args.bundle_name, args.include_video)
    print(bundle)


if __name__ == "__main__":
    main()
