"""Convert the source formats to bounded JSON Lines tables for local Spark."""

import argparse
import gzip
import json
import re
from itertools import groupby, islice
from pathlib import Path
from zipfile import ZipFile

import h5py
import ijson


def pairs(path):
    # The manual review file is a diff. A pair present on both sides is still rejected.
    pattern = re.compile(r"<(SO[A-Z0-9]{16}) (TR[A-Z0-9]{16})>")
    removed, retained = set(), set()
    with path.open(encoding="utf-8", errors="replace") as source:
        for line in source:
            if match := pattern.search(line):
                target = retained if line.startswith(">") else removed
                target.add(match.groups())
    return removed - retained


def histories(lines, limit):
    # The source is grouped by listener. A row limit would truncate the last history.
    groups = groupby(lines, key=lambda line: line.split(b"\t", 1)[0])
    for _, rows in islice(groups, limit):
        for row in rows:
            user, song, count = row.decode("ascii").rstrip().split("\t")
            plays = int(count)
            if not user or not song or plays < 1:
                raise ValueError("Expected a listener, a song and a positive play count")
            yield {"user_id": user, "song_id": song, "play_count": plays}


def plays(folder, limit):
    archive = folder / "train_triplets.txt.zip"
    with ZipFile(archive) as z, z.open("train_triplets.txt") as source:
        yield from histories(source, limit)


def write_playlists(output, mixes):
    songs = set()
    with (
        (output / "mixes.jsonl").open("w", encoding="utf-8", newline="\n") as lengths,
        (output / "positions.jsonl").open("w", encoding="utf-8", newline="\n") as slots,
    ):
        for mix in mixes:
            mix_id = mix["mix_id"]
            # Keep empty playlists in the length distribution.
            lengths.write(json.dumps({"mix_id": mix_id, "length": len(mix["playlist"])}) + "\n")
            for index, (_, song) in enumerate(mix["playlist"]):
                row = {"mix_id": mix_id, "position": index, "song_id": song}
                slots.write(json.dumps(row) + "\n")
                if song is not None:
                    songs.add(song)
    return songs


def audio(path):
    with h5py.File(path) as summary:
        metadata = summary["metadata/songs"][:]
        analyses = summary["analysis/songs"][:]
        years = summary["musicbrainz/songs"]["year"]
        for meta, row, year in zip(metadata, analyses, years, strict=True):
            yield {
                "track_id": row["track_id"].decode(),
                "artist_id": meta["artist_id"].decode(),
                "tempo": float(row["tempo"]) or None,
                "duration": float(row["duration"]),
                "loudness": float(row["loudness"]),
                "key_confidence": float(row["key_confidence"]),
                "year": int(year) or None,
            }


def mapping(path, songs, audio_tracks, rejected):
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            track, song, artist, title = line.rstrip("\r\n").split("<SEP>", 3)
            if song in songs or track in audio_tracks:
                yield {
                    "track_id": track,
                    "song_id": song,
                    "artist_name": artist or None,
                    "title": title or None,
                    "is_mismatch": (song, track) in rejected,
                }


def genres(path, tracks):
    with ZipFile(path) as z, z.open("msd_tagtraum_cd2c.cls") as lines:
        for line in lines:
            if not line.startswith(b"#"):
                track, genre = line.decode().strip().split("\t")[:2]
                if track in tracks:
                    yield {"track_id": track, "genre": genre}


def lastfm(path):
    with ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith(".json"):
                row = json.loads(z.read(name))
                yield {
                    "track_id": row["track_id"],
                    "tags": [tag for tag, _ in row["tags"]],
                    "similar_count": len(row["similars"]),
                }


def write_table(path, rows, key):
    ids = set()
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for row in rows:
            if row[key] is not None:
                ids.add(row[key])
            out.write(json.dumps(row, allow_nan=False) + "\n")
            count += 1
    print(f"{path.name:20} {count:>9,} rows")
    return ids


def prepare(raw, output, users, mixes):
    output.mkdir(parents=True, exist_ok=True)
    msd = raw / "million_song"
    taste = raw / "taste_profile"
    rejected = pairs(taste / "sid_mismatches.txt") - pairs(
        taste / "sid_matches_manually_accepted.txt"
    )

    songs = write_table(output / "plays.jsonl", plays(taste, users), "song_id")
    with gzip.open(raw / "art_of_mix/aotm2011_playlists.json.gz") as source:
        playlists = islice(ijson.items(source, "item"), mixes)
        songs.update(write_playlists(output, playlists))

    features = audio(msd / "subset_msd_summary_file.h5")
    audio_tracks = write_table(output / "audio.jsonl", features, "track_id")
    rows = mapping(msd / "unique_tracks.txt", songs, audio_tracks, rejected)
    tracks = write_table(output / "mapping.jsonl", rows, "track_id")
    if not audio_tracks.issubset(tracks):
        raise ValueError("The MSD mapping is missing audio tracks. Check the source files.")

    labels = genres(raw / "tagtraum/msd_tagtraum_cd2c.cls.zip", tracks)
    write_table(output / "genres.jsonl", labels, "track_id")
    write_table(output / "lastfm.jsonl", lastfm(raw / "lastfm/lastfm_subset.zip"), "track_id")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", type=int, default=1000)
    parser.add_argument("--mixes", type=int, default=2000)
    args = parser.parse_args()
    if min(args.users, args.mixes) <= 0:
        parser.error("Sample sizes must be positive")
    prepare(Path("data/raw"), Path("data/processed"), args.users, args.mixes)


if __name__ == "__main__":
    main()
