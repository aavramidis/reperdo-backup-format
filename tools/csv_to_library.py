#!/usr/bin/env python3
"""Convert a ReperDo-style song CSV into work/library.json (no attachments)."""

from __future__ import annotations

import argparse
import csv
import io
import json
import uuid
from pathlib import Path

HEADERS = [
    "title",
    "lyrics",
    "chords",
    "type",
    "artist",
    "key_signature",
    "time_signature",
    "accent_pattern_text",
    "composer",
    "lyricist",
    "is_favorite",
    "playlist_names",
]


def normalize_breaks(text: str) -> str:
    return text.replace("[[BR]]", "\n")


def parse_chord_sections(raw: str) -> list[dict]:
    text = raw.strip()
    if not text:
        return []
    if "[[SECTION]]" not in text:
        return [{"name": "Chords", "chordText": normalize_breaks(text)}]
    sections: list[dict] = []
    chunks = text.split("[[SECTION]]")
    for chunk in chunks:
        piece = chunk.strip()
        if not piece:
            continue
        name = "Chords"
        body = piece
        if piece.startswith("[") and "]" in piece:
            end = piece.index("]")
            name = piece[1:end].strip() or "Chords"
            body = piece[end + 1 :].strip()
        sections.append({"name": name, "chordText": normalize_breaks(body)})
    return sections


def truthy_favorite(value: str) -> bool:
    return value.strip().lower() in {"true", "1", "yes"}


def read_rows(path: Path) -> list[dict]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    text = raw.decode("utf-8")
    sample = text.splitlines()[0] if text.splitlines() else ""
    delimiter = ","
    if sample.count(";") > sample.count(",") and "," not in sample:
        delimiter = ";"
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise SystemExit("CSV has no header")
    fields = {name.strip().lower(): name for name in reader.fieldnames if name}
    if "title" not in fields:
        raise SystemExit("CSV must include a title column")
    rows = []
    for row in reader:
        mapped = {}
        for header in HEADERS:
            source = fields.get(header)
            mapped[header] = (row.get(source) or "").strip() if source else ""
        rows.append(mapped)
    return rows


def convert(csv_path: Path) -> dict:
    songs: dict = {}
    playlists: dict[str, dict] = {}
    song_types: set[str] = set()
    for index, row in enumerate(read_rows(csv_path), start=1):
        title = row["title"]
        if not title:
            continue
        song_id = str(uuid.uuid4())
        metadata = {}
        mapping = {
            "type": "type",
            "artist": "artist",
            "keySignature": "key_signature",
            "timeSignature": "time_signature",
            "accentPatternText": "accent_pattern_text",
            "composer": "composer",
            "lyricist": "lyricist",
        }
        for dest, source in mapping.items():
            if row[source]:
                metadata[dest] = row[source]
        if row["type"]:
            song_types.add(row["type"])
        song = {
            "id": song_id,
            "title": title,
            "lyrics": normalize_breaks(row["lyrics"]),
            "chordSections": parse_chord_sections(row["chords"]),
            "attachments": [],
            "isFavorite": truthy_favorite(row["is_favorite"]),
            "transposeSemitones": 0,
            "practicePitchSemitones": 0,
            "practiceTimeStretchPercent": 100,
            "practiceTransposeLinkedToChords": False,
        }
        if metadata:
            song["metadata"] = metadata
        songs[song_id] = song
        names = [part.strip() for part in row["playlist_names"].split(",") if part.strip()]
        for name in names:
            playlist = playlists.get(name)
            if playlist is None:
                playlist = {
                    "id": str(uuid.uuid4()),
                    "name": name,
                    "isFavorite": False,
                    "entries": [],
                }
                playlists[name] = playlist
            playlist["entries"].append({"type": "song", "id": song_id})
    library = {
        "songs": songs,
        "playlists": list(playlists.values()),
        "songSets": {},
    }
    if song_types:
        library["songTypes"] = sorted(song_types)
    return library


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert ReperDo CSV to library.json")
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    library = convert(args.csv_path)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(library, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({len(library['songs'])} songs)")


if __name__ == "__main__":
    main()
