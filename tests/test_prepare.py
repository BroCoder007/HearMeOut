import hashlib
import json
from io import BytesIO

import pytest

from hearmeout.fetch import fetch
from hearmeout.prepare import histories, mapping, pairs, write_playlists


def test_fetch_verifies_downloads_and_never_overwrites_an_existing_file(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"example")
    target = tmp_path / "raw/example"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="SHA-256"):
        fetch(target, source.as_uri(), "wrong")
    assert not target.exists()
    fetch(target, source.as_uri(), digest)
    source.unlink()
    fetch(target, source.as_uri(), digest)
    target.write_bytes(b"local edit")
    with pytest.raises(ValueError, match="SHA-256"):
        fetch(target, source.as_uri(), digest)
    assert target.read_bytes() == b"local edit"


def test_histories_keep_whole_users():
    source = BytesIO(b"u1\ts1\t4\nu1\ts2\t1\nu2\ts1\t3\n")
    rows = list(histories(source, 1))
    assert [row["play_count"] for row in rows] == [4, 1]
    assert {row["user_id"] for row in rows} == {"u1"}


def test_invalid_count_is_rejected():
    with pytest.raises(ValueError, match="positive"):
        list(histories([b"u1\ts1\t0\n"], 1))


def test_positions_preserve_unmatched_songs_and_empty_mixes(tmp_path):
    mixes = [
        {"mix_id": 17, "playlist": [[["a", "x"], None], [["b", "y"], "s"]]},
        {"mix_id": 18, "playlist": []},
    ]
    assert write_playlists(tmp_path, mixes) == {"s"}
    assert [
        json.loads(line)["length"] for line in (tmp_path / "mixes.jsonl").read_text().splitlines()
    ] == [2, 0]
    assert [
        json.loads(line) for line in (tmp_path / "positions.jsonl").read_text().splitlines()
    ] == [
        {"mix_id": 17, "position": 0, "song_id": None},
        {"mix_id": 17, "position": 1, "song_id": "s"},
    ]


def test_manual_exception_applies_only_to_the_reviewed_pair(tmp_path):
    song = "SO" + "1" * 16
    t1, t2 = ("TR" + digit * 16 for digit in "12")
    rejected = tmp_path / "rejected.txt"
    accepted = tmp_path / "accepted.txt"
    rejected.write_text(f"ERROR: <{song} {t1}>\nERROR: <{song} {t2}>\n")
    accepted.write_text(
        f"3d2\n< ERROR: <{song} {t1}>\n4c3\n< ERROR: <{song} {t2}>  \n---\n> ERROR: <{song} {t2}>\n"
    )
    tracks = tmp_path / "tracks.txt"
    tracks.write_text(
        f"{t1}<SEP>{song}<SEP>A<SEP>Title\n"
        f"{t2}<SEP>{song}<SEP>B<SEP>Other\n"
        "t3<SEP>s3<SEP>C<SEP>Audio only\n"
        "t4<SEP>s4<SEP>D<SEP>Unused\n"
    )
    rows = mapping(tracks, {song}, {"t3"}, pairs(rejected) - pairs(accepted))
    assert {r["track_id"]: r["is_mismatch"] for r in rows} == {t1: False, t2: True, "t3": False}
