"""Render Review 1 charts from the small aggregates in the report."""

from math import isfinite, nan
from pathlib import Path

from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

INK = "#18344b"
TEAL = "#087871"
BLUE = "#365ea8"


def _label(value, width=26):
    text = " ".join(str(value).split())
    return text if len(text) <= width else text[: width - 1].rstrip() + "…"


def _panel(ax, title, rows):
    ax.set_title(title, loc="left", pad=12, weight="bold", color=INK)
    if not rows:
        ax.set_axis_off()
        ax.text(0.5, 0.5, "No observations", ha="center", color=INK)
        return False
    ax.tick_params(length=0, pad=6)
    ax.set_axisbelow(True)
    return True


def _ranking(ax, title, rows, unit, pairs=False):
    if not _panel(ax, title, rows):
        return
    names, counts = zip(*rows)
    if pairs:
        labels = [
            " + ".join(_label(part.split(" (")[0], 21) for part in name.split(" + ", 1))
            for name in names
        ]
    else:
        labels = [_label(name) for name in names]
    bars = ax.barh(range(len(rows)), counts, height=0.65, color=TEAL)
    ax.set_yticks(range(len(rows)), labels)
    ax.invert_yaxis()
    ax.bar_label(bars, [f"{n:,}" for n in counts], padding=5, color=INK, fontsize=9)
    ax.margins(x=0.28, y=0.02)
    ax.set_xticks([])
    ax.set_xlabel(unit)


def _distribution(ax, title, rows, x_label, y_label):
    if not _panel(ax, title, rows):
        return
    x, y = zip(*rows)
    ax.scatter(x, y, color=BLUE, alpha=0.75, s=24, linewidths=0)
    for axis, values, label, scale in [
        (ax.xaxis, x, x_label, ax.set_xscale),
        (ax.yaxis, y, y_label, ax.set_yscale),
    ]:
        if min(values) > 0 and max(values) >= 100 * min(values):
            scale("log")
            axis.set_major_formatter("{x:,.0f}")
            axis.set_label_text(f"{label} (log scale)")
        else:
            axis.set_major_locator(MaxNLocator(nbins=6, integer=True))
            axis.set_label_text(label)
    ax.minorticks_off()
    ax.grid(color="#dde6ed")


def _coverage(ax, rows):
    if not _panel(ax, "Dataset overlap", rows):
        return
    for i, (_, matched, total) in enumerate(rows):
        ax.barh(i, 1, height=0.56, color="#e2ebf4")
        if total:
            ax.barh(i, matched / total, height=0.56, color=BLUE)
        label = f"{matched:,} / {total:,}" if total else "No input"
        ax.text(1.04, i, label, va="center", color=INK, fontsize=9)
    ax.set_yticks(range(len(rows)), [_label(row[0]) for row in rows])
    ax.invert_yaxis()
    ax.set_xticks([0, 0.5, 1], ["0%", "50%", "100%"])
    ax.set_xlim(0, 1.55)
    ax.set_xlabel("Matched / total")


def _correlation(ax, data):
    labels = [_label(name.replace("_", " "), 16) for name in data.get("labels", [])]
    if not _panel(ax, "Audio feature correlations", labels):
        return
    matrix = [[nan if x is None else x for x in row] for row in data["matrix"]]
    ax.imshow(matrix, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xticks(range(len(labels)), labels, rotation=35, ha="right")
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            text = f"{value:z.2f}" if isfinite(value) else "—"
            color = "white" if abs(value) >= 0.6 else INK
            ax.text(j, i, text, ha="center", va="center", color=color, fontsize=9)


def _dashboard(title):
    fig = Figure(figsize=(17, 12), layout="constrained")
    fig.suptitle(title, fontsize=19, weight="bold", color=INK)
    fig.get_layout_engine().set(w_pad=0.32, h_pad=0.20)
    return fig, fig.subplots(2, 2).flat


def render(summary: dict, output: Path) -> None:
    """Write both dashboards without opening a window or starting Spark."""
    output.mkdir(parents=True, exist_ok=True)
    style = {
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "text.parse_math": False,
        "text.color": INK,
    }
    with rc_context(style):
        fig, (artists, songs, counts, lengths) = _dashboard("HearMeOut  /  Listening and playlists")
        _ranking(artists, "Most played artists", summary.get("artists", [])[:20], "Plays")
        _distribution(
            songs, "Songs per listener", summary.get("songs_per_user"), "Unique songs", "Listeners"
        )
        _distribution(
            counts,
            "Play count distribution",
            summary.get("play_counts"),
            "Plays",
            "Listener–song pairs",
        )
        _distribution(
            lengths, "Playlist lengths", summary.get("playlist_lengths"), "Songs", "Playlists"
        )
        fig.savefig(output / "listening.png", dpi=135)

        fig, (genres, pairs, coverage, audio) = _dashboard("HearMeOut  /  Catalogue and overlap")
        _ranking(genres, "Genre distribution", summary.get("genres"), "Tracks")
        _ranking(pairs, "Frequent song pairs", summary.get("pairs"), "Playlists", pairs=True)
        _coverage(coverage, summary.get("coverage"))
        _correlation(audio, summary.get("correlation") or {})
        fig.savefig(output / "catalogue.png", dpi=135)
