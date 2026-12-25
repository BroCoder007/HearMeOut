# Contributing to HearMeOut

For Review 1, we want to show how listening data can help someone discover music. In our sample, one listener accounts for all 1,890 plays of the top artist. Repeated plays tell us something about that person's taste. They tell us very little about how many people like the artist.

That distinction shapes the project. We use audio features to describe recordings, artist sets to compare listeners, play counts to learn preferences and playlist order to test what might fit next. **Build one experiment that another teammate can run, check and explain.** A simple baseline winning is a useful result.

## Find your issue

Open the linked issue for the starter code, file paths, acceptance checks and a copyable AI prompt. The last column gives the prerequisite. Once #3 lands on `main`, Rupesh, Viswesh and Nikhil can work in parallel.

| Owner | Feature | Branch | Depends on |
| --- | --- | --- | --- |
| Abhinav | [#2 Prepare the sample](https://github.com/BroCoder007/HearMeOut/issues/2) | `review1/data-foundation` | None |
| Abhinav | [#3 Integrate and report](https://github.com/BroCoder007/HearMeOut/issues/3) | `review1/spark-demo` | #2 |
| Rupesh | [#4 Audit audio features](https://github.com/BroCoder007/HearMeOut/issues/4) | `review1/audio-quality` | #3 |
| Rupesh | [#5 Classify genre](https://github.com/BroCoder007/HearMeOut/issues/5) | `review1/genre-baseline` | #4 |
| Viswesh | [#6 Find similar listeners](https://github.com/BroCoder007/HearMeOut/issues/6) | `review1/listener-similarity` | #3 |
| Viswesh | [#7 Cluster listeners](https://github.com/BroCoder007/HearMeOut/issues/7) | `review1/clustroids` | #6 |
| Nikhil | [#8 Continue playlists](https://github.com/BroCoder007/HearMeOut/issues/8) | `review1/playlist-continuation` | #3 |
| Nikhil | [#9 Recommend unseen songs](https://github.com/BroCoder007/HearMeOut/issues/9) | `review1/implicit-als` | #3 |

### What each person should demonstrate

- **Abhinav** maintains the shared [pipeline](src/hearmeout/pipeline.py). Show how one valid recording is selected per song and why an ambiguous match leaves the play intact. Check that total plays and playlist lengths survive integration.
- **Rupesh** starts with `frames["tracks"]`. In `audio_quality.py`, expose `training_tracks(tracks)` and `FEATURES` for duration, tempo, loudness and key confidence. Record exclusions. In `genre.py`, split by artist before fitting a random forest. Compare macro F1 and accuracy with the training majority genre. Keep tags and identifiers out of the feature vector.
- **Viswesh** starts with `frames["listens"]`. In `similarity.py`, expose `artist_sets(listens)` using distinct, nonblank `artist_name` values so replays count once. Check MinHashLSH candidates against exact Jaccard similarity at 0.3 on up to 100 listeners. In `clustroids.py`, reuse those sets and choose an actual member to represent each cluster. Compare mean distance with a single cluster.
- **Nikhil** runs two independent experiments. In `continuation.py`, split entire mixes before counting pairs in `frames["playlist_tracks"]`. Hide the final distinct mapped song and report HitRate@10. In `als.py`, hold out one song per eligible listener from `frames["listens"]`. Compare implicit ALS with popularity using Recall@10 and NDCG@10. For both tasks, exclude seen songs and count unseen test targets missing from training as misses.

## Start from the same sample

Follow the [README setup](README.md#prepare-the-review-1-sample) with Python 3.12 and JDK 21. Run commands from the repository root with the virtual environment active. Before #3 merges, you can try the [demo branch](https://github.com/BroCoder007/HearMeOut/pull/11) locally. Start your feature from updated `main` once its prerequisite has merged.

The default run should give **1,000 listeners, 143,261 plays and 2,000 playlists**. Compare `reports/generated/summary.json` with the [review findings](docs/review-1.md). If counts differ, check your [source files and sample limits](docs/data.md) before comparing metrics.

Here is the workflow for #4. Substitute your issue's branch and paths throughout. If you work from a fork, use `git fetch upstream` and start from `upstream/main` with the original repository configured as `upstream`. Push to your fork.

```sh
git status --short
git fetch origin
git switch --no-track -c review1/audio-quality origin/main
```

## Implement one feature

Put the module in `src/hearmeout/`, its tests in `tests/` and a short write-up in `docs/`. Keep Spark setup in `main()` and pass DataFrames to the functions you test. This example checks how many audio tracks have a label. Replace the count with your feature logic.

```python
from hearmeout.pipeline import integrate, load_tables, session


def main():
    spark = session()
    try:
        frames = integrate(load_tables(spark))
        audio = frames["tracks"].where("duration IS NOT NULL")
        print("Audio tracks with genre", audio.where("genre IS NOT NULL").count())
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
```

Keep the three tables separate. A track represents a recording, a listen represents a listener–song total, and a playlist entry represents one position. Joining listens to playlist positions by song would multiply plays. Apply experiment-specific filters inside your module. Discuss shared schema changes with the team first.

**Using an AI agent?** Paste the full prompt from your issue and point the agent to this guide. Tell it which branch you already created. Ask it to explain each changed file, show the test results and identify any step it skipped. Read the diff and make sure you can explain the result yourself before authorizing a push.

## Test and open a pull request

Use invented records for tests so they run offline. Include a case that could change the result. For example, `[A, A, B]` has three playlist positions and contributes one pair `(A, B)`. Run the full suite and your module, then inspect the staged changes.

```sh
python -m pytest -q
python -m hearmeout.audio_quality
git add -- src/hearmeout/audio_quality.py tests/test_audio_quality.py docs/audio-quality.md
git diff --cached --check
git diff --cached
```

Keep datasets, listener IDs, predictions, models, notebook outputs and generated reports local. Once the diff covers only your issue, commit and push.

```sh
git commit -m "Audit audio features and genre coverage"
git push -u origin review1/audio-quality
```

Open one PR against `main` using the [PR template](.github/pull_request_template.md) and [worked example](https://github.com/BroCoder007/HearMeOut/issues/1). Include the commands you ran, observed results, sample size, exclusions and one limitation. For model comparisons, give the split, seed and baseline on the same test set. End with `Closes #4` using your own feature number. Leave the PR open for team review.
