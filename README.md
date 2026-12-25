# HearMeOut

HearMeOut studies three questions about music listening. Can audio features predict genre? Do listeners with similar artist collections enjoy the same songs? Can we recommend an unheard song for a listener or a playlist?

## Prepare the Review 1 sample

Use Python 3.12 and a JDK with `JAVA_HOME` set. Run commands from the repository root. The local demo uses PySpark 4.3.0. See the [Spark installation guide](https://spark.apache.org/docs/4.3.0/api/python/getting_started/install.html) for platform requirements.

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
```

Tests use invented records and run without any dataset downloads. The five linked sources take about 669 MB. The default sample uses 1,000 complete listening histories, 2,000 playlists and the 10,000-track MSD summary. Read the [source notes](docs/data.md) before downloading, especially for research-use conditions, checksums and the optional FMA archive.

## Contributing

Pick your [assigned feature](https://github.com/BroCoder007/HearMeOut/issues) and use its branch, code example and acceptance checks. Each issue includes a prompt you can paste into your editor. See [the sample PR](https://github.com/BroCoder007/HearMeOut/issues/1) for the expected evidence. Keep data and individual listening histories out of Git.
