# HearMeOut

HearMeOut studies three questions about music listening. Can audio features predict genre? Do listeners with similar artist collections enjoy the same songs? Can we recommend an unheard song for a listener or a playlist?

[Review 1 findings](docs/review-1.md) · [Listening charts](reports/review-1/listening.png) · [Catalogue charts](reports/review-1/catalogue.png) · [Walkthrough](notebooks/review-1.ipynb)

## Prepare the Review 1 sample

Use Python 3.12 and JDK 21 with `JAVA_HOME` set. Run commands from the repository root. The local demo uses PySpark 4.3.0. See the [Spark installation guide](https://spark.apache.org/docs/4.3.0/api/python/getting_started/install.html) for platform requirements.

On Windows PowerShell, start with

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, use `python3.12 -m venv .venv` followed by `source .venv/bin/activate`. If activation is unavailable on Windows, replace `python` below with `.\.venv\Scripts\python.exe`.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m hearmeout.fetch
python -m hearmeout.prepare
python -m hearmeout.review --export
```

Tests use invented records and run without any dataset downloads. The five linked sources take about 669 MB. The default sample uses 1,000 complete listening histories, 2,000 playlists and the 10,000-track MSD summary. Read the [source notes](docs/data.md) before downloading, especially for research-use conditions, checksums and the optional FMA archive.

## Run the demo

After preparation, rerun `python -m hearmeout.review` to refresh both dashboards and `reports/generated/summary.json`. The summary includes column types, null counts and duplicate keys. Add `--export` to write the three joined tables as JSON Lines under `data/integrated/`. Windows users may see a warning about missing `winutils.exe`. The local export uses Python file streams.

For a live walkthrough, install `python -m pip install ipykernel`, open [the notebook](notebooks/review-1.ipynb) in a Jupyter-compatible editor and select the project environment. The notebook uses the same functions as the command line.

## Team tasks

Start with the [contributing guide](CONTRIBUTING.md) for the project goals, feature dependencies and a worked example from branch creation to pull request.

| Owner | First feature | Second feature |
| --- | --- | --- |
| Abhinav | [Prepare the sample](https://github.com/BroCoder007/HearMeOut/issues/2) | [Integrate and report](https://github.com/BroCoder007/HearMeOut/issues/3) |
| Rupesh | [Audit audio features](https://github.com/BroCoder007/HearMeOut/issues/4) | [Classify genre](https://github.com/BroCoder007/HearMeOut/issues/5) |
| Viswesh | [Find similar listeners](https://github.com/BroCoder007/HearMeOut/issues/6) | [Cluster by Jaccard distance](https://github.com/BroCoder007/HearMeOut/issues/7) |
| Nikhil | [Continue playlists](https://github.com/BroCoder007/HearMeOut/issues/8) | [Evaluate implicit ALS](https://github.com/BroCoder007/HearMeOut/issues/9) |

Each issue includes starter code, acceptance checks and a prompt you can paste into your AI agent. See [the sample PR](https://github.com/BroCoder007/HearMeOut/issues/1) for the expected evidence.
