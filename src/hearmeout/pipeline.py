"""Shared local Spark tables for the Review 1 experiments."""

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

SCHEMAS = {
    "audio": """
        track_id string, artist_id string, tempo double, duration double,
        loudness double, key_confidence double, year int
    """,
    "mapping": """
        track_id string, song_id string, artist_name string, title string, is_mismatch boolean
    """,
    "genres": "track_id string, genre string",
    "lastfm": "track_id string, tags array<string>, similar_count int",
    "plays": "user_id string, song_id string, play_count long",
    "mixes": "mix_id long, length int",
    "positions": "mix_id long, position int, song_id string",
}


def session():
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("HearMeOut")
        .config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def load_tables(spark, directory=Path("data/processed")):
    return {
        name: spark.read.schema(schema)
        .option("mode", "FAILFAST")
        .json((directory / f"{name}.jsonl").resolve().as_posix())
        for name, schema in SCHEMAS.items()
    }


def integrate(tables):
    """Keep recording, listening and playlist grains separate."""
    tracks = tables["mapping"]
    for source in ("audio", "genres", "lastfm"):
        tracks = tracks.join(tables[source], "track_id", "left")

    # Choosing an arbitrary recording would attach the wrong artist or genre.
    eligible = tables["mapping"].where(~F.col("is_mismatch"))
    lookup = (
        eligible.groupBy("song_id")
        .agg(F.countDistinct("track_id").alias("n"), F.min("track_id").alias("track_id"))
        .where("n = 1")
        .drop("n")
    )
    plays = (
        tables["plays"].groupBy("user_id", "song_id").agg(F.sum("play_count").alias("play_count"))
    )
    listens = plays.join(lookup, "song_id", "left").join(
        tracks.select("track_id", "artist_name", "genre"), "track_id", "left"
    )
    playlists = tables["positions"].join(lookup, "song_id", "left")
    return {"tracks": tracks, "listens": listens, "playlist_tracks": playlists}
