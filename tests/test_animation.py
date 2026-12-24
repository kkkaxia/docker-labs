"""The animation in the README shows the saved sizes and stays short."""

import re
import runpy

import pytest
from PIL import Image

from dockerlabs import settings

animation = runpy.run_path(str(settings.LABS / "animation.py"))


@pytest.mark.parametrize("name", animation["STEPS"])
def test_the_changes_add_up_to_the_final_size(name):
    sizes = animation["sizes"](name)
    assert sizes[0] + sum(animation["changes"](sizes)) == pytest.approx(sizes[-1])


@pytest.mark.parametrize(("readme", "point"), [("README.md", "."), ("README.pl.md", ",")])
def test_the_alt_text_names_the_first_and_the_last_size(readme, point):
    text = (settings.ROOT / readme).read_text(encoding="utf-8")
    alt = re.search(r'<img src="docs/sizes.gif" alt="([^"]*)"', text)[1]
    ends = [f"{size} MB".replace(".", point) for name in animation["STEPS"] for size in animation["sizes"](name)[::4]]
    assert re.findall(r"[\d.,]+ MB", alt) == ends


def test_the_file_is_small_short_and_rests_on_the_result():
    with Image.open(animation["OUT"]) as gif:
        durations = []
        for i in range(gif.n_frames):
            gif.seek(i)
            durations.append(gif.info["duration"])
        assert gif.width == 900
    assert 6000 <= sum(durations) <= 12000
    assert 2000 <= durations[-1] <= 3000
    assert animation["OUT"].stat().st_size < 2_000_000
