from copy import deepcopy

import pytest
from PIL import Image

from hearmeout.plots import render

SAMPLE = {
    "artists": [["A long artist name " * 5, 1090], ["Ke$ha", 8]],
    "genres": [["Folk", 10], ["Rock", 5]],
    "songs_per_user": [[1, 1000], [200, 3]],
    "play_counts": [[1, 7], [2, 9]],
    "playlist_lengths": [[4, 1]],
    "pairs": [["First title " * 6 + " + " + "Second title " * 6, 5]],
    "coverage": [["Audio tracks", 8, 10], ["Missing playlist IDs", 0, 0]],
    "correlation": {
        "labels": ["tempo", "loudness"],
        "matrix": [[1.0, None], [None, None]],
    },
}


@pytest.mark.parametrize("summary", [{}, SAMPLE])
def test_render_writes_both_dashboards_without_changing_summary(tmp_path, summary):
    original = deepcopy(summary)
    output = tmp_path / "charts"
    render(summary, output)

    assert summary == original
    for name in ["listening.png", "catalogue.png"]:
        with Image.open(output / name) as image:
            assert image.format == "PNG"
            image.verify()
