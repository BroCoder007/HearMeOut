# Review 1 data

## What to download

Use these sources for coursework and check the [Tagtraum terms](https://www.tagtraum.com/msd_genre_datasets.html) and each publisher's conditions before reuse. Keep source files and row-level outputs on your machine. We use numeric audio descriptors and metadata. No recordings are needed.

| Source | File under `data/raw/` | Purpose |
| --- | --- | --- |
| [Million Song Dataset](http://millionsongdataset.com/pages/getting-dataset/) | `million_song/subset_msd_summary_file.h5` | Compact 10,000-track summary with audio descriptors and artist IDs. The downloader uses a [pinned copy](https://github.com/bgmartins/geocoding-music/tree/175dcfc1d5bbc3ed797708883bcb6194f7512fbe/MillionSongSubset/AdditionalFiles). |
| [MSD additional files](http://millionsongdataset.com/pages/additional-datasets/) | `million_song/unique_tracks.txt` | One million recordings with song, artist and title information. Needed for plays outside the audio subset. |
| [Taste Profile](http://millionsongdataset.com/tasteprofile/) | `taste_profile/train_triplets.txt.zip`, `sid_mismatches.txt`, `sid_matches_manually_accepted.txt` | Implicit feedback and corrections to song-to-track matches. |
| [Tagtraum CD2C](https://www.tagtraum.com/msd_genre_datasets.html) | `tagtraum/msd_tagtraum_cd2c.cls.zip` | 191,401 unambiguous track labels for the genre experiment. |
| [Art of the Mix](https://brianmcfee.net/data/aotm2011.html) | `art_of_mix/aotm2011_playlists.json.gz` | Ordered playlists, including entries with no MSD match. |
| [Last.fm MSD](http://millionsongdataset.com/lastfm/) | `lastfm/lastfm_subset.zip` | Track tags and similarity links. Keep the raw archive for weights and individual links. |
| [Free Music Archive](https://github.com/mdeff/fma) | `fma/fma_metadata.zip` | Optional 358 MB backup for a separate genre experiment. FMA has its own identifiers. |

The [download manifest](../src/hearmeout/fetch.py) pins the URLs and SHA-256 digests used for this review. Some legacy MSD files are served over HTTP. The digest checks that each download matches this snapshot. If a check fails, inspect the source before replacing the file. Existing files are checked and left in place. If a host is down, a verified copy at the same relative path also works.

```sh
python -m hearmeout.fetch --with-fma
python -m hearmeout.fetch --check --with-fma
python -m hearmeout.prepare --users 1000 --mixes 2000
```

Omit `--with-fma` in both commands to skip the backup. The ZIPs stay compressed. Preparation streams the first N complete user groups and the first M playlist records in source order. It scans the full mapping and retains all candidate recordings for those songs plus the audio subset. The selection is repeatable and potentially biased. Do not extrapolate listening patterns to all users.

## Tables in `data/processed/`

Each file contains one JSON object per line. Running preparation again replaces the previous sample.

| File | Row key | Notes |
| --- | --- | --- |
| `plays.jsonl` | user_id, song_id | Positive integer play counts. No timestamp. |
| `mixes.jsonl` | mix_id | Original playlist length, including empty playlists. |
| `positions.jsonl` | mix_id, position | Zero-based original order. Null song IDs and repeated songs count toward length. User profiles are discarded. |
| `mapping.jsonl` | track_id | song_id may repeat. Includes artist_name, title and is_mismatch. |
| `audio.jsonl` | track_id | artist_id, duration in seconds, tempo in BPM, loudness in dB, key confidence from 0 to 1 and release year. Unknown tempo and year use null. |
| `genres.jsonl` | track_id | CD2C genre for the selected recordings where available. |
| `lastfm.jsonl` | track_id | Tag names and the number of similar tracks. An empty tag list is distinct from an absent Last.fm record. |

The [MSD corrections](http://millionsongdataset.com/blog/12-2-12-fixing-matching-errors/) apply to song–track **pairs**. The manual review file is a diff. A whitespace-only edit appears on both sides and remains a mismatch. The released list has 18,972 distinct rejected pairs after accounting for these edits.

Keep recording-level labels even if the corresponding song match is disputed. For listening and playlist analysis, attach a recording only when exactly one eligible track remains. Never join plays directly to playlist positions. Each side can contain several rows for the same song.
