"""Run the Review 1 checks and charts on the prepared sample."""

import argparse
import json
from itertools import combinations
from pathlib import Path

from pyspark.sql import functions as F

from hearmeout.pipeline import integrate, load_tables, session
from hearmeout.plots import render

AUDIO = ["duration", "tempo", "loudness", "key_confidence"]
KEYS = {
    "mixes": ["mix_id"],
    "plays": ["user_id", "song_id"],
    "positions": ["mix_id", "position"],
    "listens": ["user_id", "song_id"],
    "playlist_tracks": ["mix_id", "position"],
}


def profile(name, frame):
    keys = KEYS.get(name, ["track_id"])
    stats = frame.agg(
        F.count("*").alias("rows"),
        F.countDistinct(F.struct(*keys)).alias("unique"),
        *(F.count(c).alias(c) for c in frame.columns),
    ).first()
    return {
        "schema": dict(frame.dtypes),
        "rows": stats.rows,
        "duplicate_keys": stats.rows - stats.unique,
        "missing": {c: stats.rows - stats[c] for c in frame.columns},
    }


def distribution(frame, column):
    frequencies = frame.groupBy(column).count().orderBy(column)
    return [list(row) for row in frequencies.collect()]


def frequent_pairs(playlist_tracks, tracks):
    # A repeated song contributes just once to a pair's support in each mix.
    members = playlist_tracks.dropna(subset=["track_id"]).select("mix_id", "track_id").distinct()
    left = members.withColumnRenamed("track_id", "a")
    right = members.withColumnRenamed("track_id", "b")
    top = (
        left.join(right, "mix_id")
        .where("a < b")
        .groupBy("a", "b")
        .count()
        .orderBy(F.desc("count"), "a", "b")
        .limit(10)
    )
    for side in ("a", "b"):
        names = tracks.select(F.col("track_id").alias(side), F.col("title").alias(side + "_title"))
        top = top.join(names, side, "left")
    return [
        [f"{row.a_title or row.a} + {row.b_title or row.b}", row["count"]]
        for row in top.orderBy(F.desc("count"), "a", "b").collect()
    ]


def correlations(audio):
    complete = audio.dropna(subset=AUDIO)
    pairs = list(combinations(range(len(AUDIO)), 2))
    values = complete.agg(F.count("*"), *(F.corr(AUDIO[i], AUDIO[j]) for i, j in pairs)).first()
    matrix = [[1.0 if i == j else None for i in range(len(AUDIO))] for j in range(len(AUDIO))]
    for (i, j), value in zip(pairs, values[1:]):
        matrix[i][j] = matrix[j][i] = value
    return {"labels": AUDIO, "matrix": matrix, "complete_rows": values[0]}


def summarize(tables, frames):
    profiles = {name: profile(name, df) for name, df in (tables | frames).items()}
    for name, stats in profiles.items():
        if stats["duplicate_keys"] and name != "plays":
            raise ValueError(f"Duplicate keys in {name}")
    tracks, listens, playlists = (frames[name] for name in ("tracks", "listens", "playlist_tracks"))
    totals = listens.agg(
        F.sum("play_count"),
        F.countDistinct("user_id"),
        F.countDistinct("song_id"),
        F.sum(F.when(F.col("track_id").isNotNull(), F.col("play_count")).otherwise(0)),
    ).first()
    if totals[0] != tables["plays"].agg(F.sum("play_count")).first()[0]:
        raise ValueError("The song lookup changed total plays")
    if profiles["playlist_tracks"]["rows"] != profiles["positions"]["rows"]:
        raise ValueError("The song lookup changed playlist lengths")

    audio = tables["audio"]
    artists = (
        listens.dropna(subset=["artist_name"])
        .groupBy("artist_name")
        .agg(F.sum("play_count").alias("plays"))
        .orderBy(F.desc("plays"), "artist_name")
        .limit(20)
    )
    labels = (
        tracks.dropna(subset=["genre"]).groupBy("genre").count().orderBy(F.desc("count"), "genre")
    )
    histories = listens.groupBy("user_id").count().withColumnRenamed("count", "songs")
    lengths = tables["mixes"]
    if lengths.agg(F.sum("length")).first()[0] != profiles["positions"]["rows"]:
        raise ValueError("Playlist lengths disagree with position counts")
    overlap = [
        [
            "Listens with track",
            profiles["listens"]["rows"] - profiles["listens"]["missing"]["track_id"],
            profiles["listens"]["rows"],
        ],
        [
            "Playlist slots with track",
            profiles["positions"]["rows"] - profiles["playlist_tracks"]["missing"]["track_id"],
            profiles["positions"]["rows"],
        ],
    ]
    for source, label in [
        (tables["genres"], "Audio with genre"),
        (tables["lastfm"], "Audio with Last.fm"),
        (tables["lastfm"].where(F.size("tags") > 0), "Audio with tags"),
    ]:
        matches = audio.join(source, "track_id", "left_semi").count()
        overlap.append([label, matches, profiles["audio"]["rows"]])
    return {
        "profiles": profiles,
        "plays": totals[0],
        "listeners": totals[1],
        "songs": totals[2],
        "matched_plays": totals[3],
        "mixes": lengths.count(),
        "artists": [list(row) for row in artists.collect()],
        "genres": [list(row) for row in labels.collect()],
        "songs_per_user": distribution(histories, "songs"),
        "play_counts": distribution(listens, "play_count"),
        "playlist_lengths": distribution(lengths, "length"),
        "pairs": frequent_pairs(playlists, tracks),
        "coverage": overlap,
        "correlation": correlations(audio),
    }


def export(frames, output):
    # Use local streams to avoid requiring Hadoop's native Windows writer.
    output.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        lines = frame.select(F.to_json(F.struct("*"), {"ignoreNullFields": "false"}))
        with (output / f"{name}.jsonl").open("w", encoding="utf-8", newline="\n") as target:
            for row in lines.toLocalIterator():
                target.write(row[0] + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="save local integrated JSON Lines")
    args = parser.parse_args()
    spark = session()
    try:
        tables = load_tables(spark)
        frames = {name: frame.cache() for name, frame in integrate(tables).items()}
        summary = summarize(tables, frames)
        if args.export:
            export(frames, Path("data/integrated"))
    finally:
        spark.stop()

    output = Path("reports/generated")
    render(summary, output)
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(
        f"{summary['listeners']:,} listeners, {summary['plays']:,} plays, {summary['mixes']:,} playlists"
    )
    for label, count, total in summary["coverage"]:
        print(f"{label}: {count:,} / {total:,}")
    print(f"Charts and checks: {output}")


if __name__ == "__main__":
    main()
