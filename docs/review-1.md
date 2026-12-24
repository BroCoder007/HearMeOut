# Review 1 · Music listening analytics and playlist recommendation

**Question for the demo**  Does the artist with the most plays also reach the most people?

One listener accounts for all 1,890 plays of the top artist in our sample. The median listener played 28 distinct songs. Counting plays alone can make an individual preference look popular across the group. That distinction motivates two experiments. We will use artist sets to compare listeners and play counts to estimate confidence in personal recommendations.

## What runs today

The [walkthrough](../notebooks/review-1.ipynb) and [command line](../README.md) share a PySpark pipeline. The [source notes](data.md) explain sampling, identifiers and usage conditions. All results below come from the first 1,000 complete Taste Profile histories and the first 2,000 Art of the Mix playlists. The order is fixed, so a different sample could give different rankings.

```mermaid
flowchart TD
    A[MSD summary] -->|track_id| T[Tracks]
    B[Tagtraum CD2C] -->|track_id| T
    C[Last.fm MSD] -->|track_id| T
    D[Full MSD mapping] --> T
    D --> M[Unique eligible song to track matches]
    E[Taste Profile corrections] --> M
    F[Taste Profile plays] -->|song_id| L[Listener and song counts]
    M --> L
    T -->|artist and genre| L
    G[Art of the Mix] -->|song_id| P[Ordered playlist entries]
    M --> P
    T --> H[Genre classification]
    L --> I[Listener similarity and clustering]
    L --> J[Personal recommendations]
    P --> K[Playlist continuation]
```

The final four boxes are planned experiments. The implemented tables keep three different units of analysis. A track is a recording, a listen row is a listener–song total, and a playlist entry is a position in a mix. Joining the last two directly would count a play again for every playlist containing that song.

## What the data can support

| Check | Result | Consequence |
| --- | ---: | --- |
| Plays before and after integration | 143,261 → 143,261 | No change in total listening volume |
| Listener–song rows with one valid track | 45,778 / 49,631 | Artist analysis covers 92.2% of rows, or 133,077 plays |
| Playlist entries with one valid track | 15,856 / 39,041 | Use all positions for length and only resolved songs for pairs |
| MSD audio tracks with a genre | 2,250 / 10,000 | Hold out entire artists when testing classification |
| MSD audio tracks with a Last.fm record | 9,330 / 10,000 | Only 4,833 have at least one tag |
| Tracks with all four audio descriptors | 9,975 / 10,000 | Exclude the 25 unknown tempos from correlation estimates |

The sample covers 27,760 distinct listened-to songs and 47,919 selected recordings, including the audio subset and playlist candidates. All declared row keys were unique. Among playlist positions, 21,487 had no source song ID. A further 1,698 had no unique eligible recording. Those entries still occupy their original positions. In the audio subset, 5,320 release years were unknown. Year is excluded from the feature set.

### Listening and playlist length

![Ranked artists, songs per listener, play counts and playlist length](../reports/review-1/listening.png)

Of 49,631 listener–song rows, 29,615 have exactly one play. The long tail makes a popularity baseline important. The median playlist length is 19 entries, counting repeats and unmapped songs. Artist rankings use the supplied artist names. Aliases can split one artist and namesakes can be confused.

### Genre, pairs and audio features

![Genre counts, frequent pairs, source overlap and Pearson correlations](../reports/review-1/catalogue.png)

The genre chart counts all 19,482 labeled recordings in the selected catalogue. Only 2,250 of those also have audio descriptors. Rock accounts for 10,185 catalogue labels, so report per-class performance alongside accuracy. Tempo and loudness have the largest absolute off-diagonal Pearson correlation in the sample, about 0.17.

We count each unordered pair once per playlist, even when a song repeats. The two most frequent pairs each occur in just three mixes. This is weak evidence for sequence prediction. Test whether pair counts help on held-out playlists before using them for recommendations.

## Experiments and evaluation

| Owner | Next step | How we will check it |
| --- | --- | --- |
| Rupesh · Unit 1 | Audit duration, tempo, loudness and key confidence. Fit a seeded random forest to capture nonlinear relationships. Omit tags and IDs to avoid leakage. | Split by artist, compare with the majority genre and report macro F1, accuracy and support by class. |
| Viswesh · Unit 2 | Encode distinct artist names per listener. Use [MinHashLSH](https://spark.apache.org/docs/latest/ml-features.html#minhash-for-jaccard-distance) for candidates and compute exact Jaccard similarity on each pair. | Compare qualifying pairs with exhaustive search on up to 100 listeners. Report recall at similarity 0.3, runtime and missing artist coverage. |
| Viswesh · Unit 3 | Cluster with Jaccard distance. Choose a clustroid, the member with the smallest total distance to the other members. | Compare mean distance and cluster sizes with a single-cluster baseline. Bound the exact experiment to 100 listeners. |
| Nikhil · Unit 3 | Fit [implicit ALS](https://spark.apache.org/docs/latest/ml-collaborative-filtering.html) to listener counts. Test playlist continuation separately using training-only co-occurrences. | For ALS, hold out one song per eligible listener and report Recall@10, NDCG@10 and coverage. For playlists, split by mix, hide the final distinct mapped song and measure HitRate@10. Compare both with popularity. |

Taste Profile has no event times. The ALS holdout tests recovery of a hidden preference. Only Art of the Mix provides playlist order. Keep unseen targets in the denominator and report how many have no training signal.

## Handoff

1. Run the [setup and demo](../README.md) and check `reports/generated/summary.json` against the table above.
2. Use the [team issues](../README.md#team-tasks) to implement the small experiments. Reuse the following entry point. Only collect bounded summaries from Spark.
3. Compare results under the same split before increasing sample sizes. Record the chosen limits, exclusions, seed, baseline and runtime with each experiment.

```python
from hearmeout.pipeline import integrate, load_tables, session

spark = session()
try:
    frames = integrate(load_tables(spark))
    frames["tracks"].printSchema()
    frames["listens"].groupBy("genre").count().orderBy("genre").show()
    frames["playlist_tracks"].printSchema()
finally:
    spark.stop()
```
