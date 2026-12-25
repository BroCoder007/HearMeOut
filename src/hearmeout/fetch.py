"""Download the research data and check each file against the Review 1 snapshot."""

import argparse
import hashlib
import shutil
from pathlib import Path
from urllib.request import urlopen

MSD = "http://millionsongdataset.com/sites/default/files"
SOURCES = {
    "million_song/subset_msd_summary_file.h5": (
        (
            "https://raw.githubusercontent.com/bgmartins/geocoding-music/"
            "175dcfc1d5bbc3ed797708883bcb6194f7512fbe/MillionSongSubset/AdditionalFiles/"
            "subset_msd_summary_file.h5"
        ),
        "346a37db44e1403021e29c93ebecd0b956c7dd6efc86d2adaa85b6361efb8e4d",
    ),
    "million_song/unique_tracks.txt": (
        f"{MSD}/AdditionalFiles/unique_tracks.txt",
        "f9bb19e7f5d39b22c958a3653f0fac60411fb0e4f0405f5a547d613d81adaa3a",
    ),
    "taste_profile/train_triplets.txt.zip": (
        f"{MSD}/challenge/train_triplets.txt.zip",
        "307d95b69a8c7aa6dca3e2c078dd0493828991e1861caa3ee7680cb4ee6210e9",
    ),
    "taste_profile/sid_mismatches.txt": (
        f"{MSD}/tasteprofile/sid_mismatches.txt",
        "5aae73d9ef1611ad9e875d72bacd41801b1f07865f2954ecfec45acc8ecdf70d",
    ),
    "taste_profile/sid_matches_manually_accepted.txt": (
        f"{MSD}/tasteprofile/sid_matches_manually_accepted.txt",
        "3cbcd4401f440dda4e7157da46759b0c6f5c51a9dda2466306884fec6674372a",
    ),
    "tagtraum/msd_tagtraum_cd2c.cls.zip": (
        "https://www.tagtraum.com/genres/msd_tagtraum_cd2c.cls.zip",
        "9c7e3437978a9adc823cabe14260fdaa6cb272e1dbaafa68cb3d65c1a93bcb11",
    ),
    "art_of_mix/aotm2011_playlists.json.gz": (
        "https://brianmcfee.net/data/aotm2011_playlists.json.gz",
        "bafd7329784201d874be6b4f440d832b243d011dc6f1d51f99a78b7465e4c83b",
    ),
    "lastfm/lastfm_subset.zip": (
        f"{MSD}/lastfm/lastfm_subset.zip",
        "fdf41ed3741ea736947e870abadc65f91681768f362204454e428d0bf0cd6d5b",
    ),
    "fma/fma_metadata.zip": (
        "https://os.unil.cloud.switch.ch/fma/fma_metadata.zip",
        "d9527a5297a65da31c5676484d5047c3e2b8a8060ce72a46e26158be736bf265",
    ),
}


def verify(path, expected):
    with path.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(
            f"SHA-256 mismatch for {path} ({actual}). Check the source before retrying."
        )


def fetch(path, url, digest):
    if path.exists():
        verify(path, digest)
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".download")
    with urlopen(url, timeout=90) as source, partial.open("wb") as target:
        shutil.copyfileobj(source, target, length=1024 * 1024)
    verify(partial, digest)
    partial.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-fma", action="store_true", help="also get standalone FMA metadata")
    parser.add_argument("--check", action="store_true", help="verify existing files offline")
    args = parser.parse_args()
    for name, (url, digest) in SOURCES.items():
        if name.startswith("fma/") and not args.with_fma:
            continue
        path = Path("data/raw") / name
        print(path, flush=True)
        if args.check:
            verify(path, digest)
        else:
            fetch(path, url, digest)


if __name__ == "__main__":
    main()
