import json

import pytest

from hearmeout.pipeline import integrate, load_tables, session
from hearmeout.review import export, frequent_pairs, profile


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    # Track C has an alternative recording. Track B's alternative is rejected.
    rows = {
        "mapping": [
            {"track_id": track, "song_id": song, "title": title, "is_mismatch": mismatch}
            for track, song, title, mismatch in [
                ("a", "s1", "Alpha", False),
                ("b", "s2", "Beta", False),
                ("b2", "s2", "Wrong", True),
                ("c", "s3", "Gamma", False),
                ("c2", "s3", "Gamma live", False),
                ("d", "s4", "Rejected", True),
            ]
        ],
        "audio": [{"track_id": "b", "duration": 233.5}],
        "lastfm": [{"track_id": "a", "tags": []}],
        "genres": [{"track_id": "a", "genre": "Rock"}],
        "plays": [
            {"user_id": "u", "song_id": song, "play_count": plays}
            for song, plays in [("s1", 2), ("s1", 3), ("s2", 5), ("s3", 7), ("s4", 11), ("s5", 13)]
        ],
        "mixes": [{"mix_id": 1, "length": 5}, {"mix_id": 2, "length": 0}],
        "positions": [
            {"mix_id": 1, "position": i, "song_id": song}
            for i, song in enumerate(["s1", None, "s2", "s1", "s3"])
        ],
    }
    directory = tmp_path_factory.mktemp("prepared sample")
    for name, records in rows.items():
        (directory / f"{name}.jsonl").write_text(
            "\n".join(map(json.dumps, records)), encoding="utf-8"
        )
    spark = session()
    try:
        tables = load_tables(spark, directory)
        yield tables, integrate(tables)
    finally:
        spark.stop()


def test_mapping_does_not_multiply_or_hide_plays(sample):
    tables, frames = sample
    assert profile("plays", tables["plays"])["duplicate_keys"] == 1
    rows = frames["listens"].collect()
    assert len(rows) == 5
    assert sum(row.play_count for row in rows) == 41
    assert {row.song_id: (row.track_id, row.play_count) for row in rows} == {
        "s1": ("a", 5),
        "s2": ("b", 5),
        "s3": (None, 7),
        "s4": (None, 11),
        "s5": (None, 13),
    }


def test_empty_tags_are_distinct_from_a_missing_track(sample, tmp_path):
    _, frames = sample
    export({"tracks": frames["tracks"]}, tmp_path)
    records = (tmp_path / "tracks.jsonl").read_text(encoding="utf-8").splitlines()
    tracks = {r["track_id"]: r for r in map(json.loads, records)}
    assert tracks["a"]["genre"] == "Rock"
    assert tracks["a"]["tags"] == []
    assert tracks["b"]["tags"] is None
    assert tracks["b"]["duration"] == 233.5


def test_replays_count_for_length_but_only_once_per_pair(sample):
    _, frames = sample
    slots = frames["playlist_tracks"]
    assert [r.track_id for r in slots.orderBy("position").collect()] == ["a", None, "b", "a", None]
    assert frequent_pairs(slots, frames["tracks"]) == [["Alpha + Beta", 1]]
