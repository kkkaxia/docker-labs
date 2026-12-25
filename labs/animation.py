"""Draws the animation in the main README: two images become smaller, change after change.

python labs/animation.py
"""

import io
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

from dockerlabs import report
from dockerlabs import style as kz

LABS = Path(__file__).parent
OUT = LABS.parent / "docs" / "sizes.gif"
WIDTH, HEIGHT = 900, 460
LEFT, COLUMN, FULL = 40, 166, 640  # pixels: margin, one change, the longest bar
MOVE, FRAME = 10, 70  # frames of one change, milliseconds of one frame
FIRST, PAUSE, LAST = 1800, 1000, 2800  # milliseconds

# What changes and the variant in results.json that has it. None: nothing changes for this program in that step.
STEPS = {
    "Go program": (
        "03_go_scratch",
        [
            ("one stage", "one stage"),
            ("second stage", "Alpine"),
            None,
            ("no Alpine", "scratch"),
            ("no symbol table", "final"),
        ],
    ),
    "Python service": (
        "04_python_service",
        [
            ("one stage", "one stage"),
            ("second stage", "submitted"),
            ("new program", "fewer packages"),
            ("Alpine Linux", "Alpine"),
            ("update, no pip", "final"),
        ],
    ),
}


def sizes(name: str) -> list[float]:
    """Size after every step, in MB."""
    folder, steps = STEPS[name]
    rows = report.load(LABS / folder)["variants"]
    found = []
    for step in steps:
        found.append(rows[step[1]]["unpacked_mb"] if step else found[-1])
    return found


def changes(found: list[float]) -> list[float]:
    return [round(after - before, 1) for before, after in zip(found, found[1:], strict=False)]


def program(ax, top: float, name: str, found: list[float], scale: float, step: int, moved: float) -> None:
    """Bar of one image and the list of changes so far.

    `moved` is the finished part of the current change, 0 to 1. Only the bar moves, the number is always measured.
    """
    size = found[step - 1] + (found[step] - found[step - 1]) * moved if step else found[0]
    done = step == len(found) - 1 and moved == 1
    differences = changes(found)
    ax.text(LEFT, top, name, fontsize=12, fontweight="semibold")
    ax.add_patch(Rectangle((LEFT, top + 12), found[0] * scale, 46, color=kz.GRID))
    ax.add_patch(Rectangle((LEFT, top + 12), size * scale, 46, color=kz.SERIES[1 if done else 0]))
    text = f"{found[step]:.1f} MB"
    ax.text(LEFT + found[0] * scale + 14, top + 36, text, fontsize=19, fontweight="bold", va="center")
    for i, words in enumerate(STEPS[name][1]):
        if not words:
            continue
        x, reached = LEFT + i * COLUMN, i <= step
        ax.text(x, top + 86, words[0], fontsize=11, color=kz.MUTED if reached else kz.QUIET)
        if reached:
            largest = i > 0 and differences[i - 1] == min(differences)
            text = f"{differences[i - 1]:+.1f}" if i else f"{found[0]:.1f}"
            color = kz.ACCENT if largest else kz.INK
            ax.text(x, top + 112, text, fontsize=15, fontweight="semibold", color=color)


def picture(step: int, moved: float) -> Image.Image:
    fig = plt.figure(figsize=(WIDTH / 100, HEIGHT / 100), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, WIDTH), ylim=(HEIGHT, 0))
    ax.set_axis_off()
    title = "A second stage helps Go, a smaller base image helps Python"
    ax.text(LEFT, 48, title, fontsize=17, fontweight="semibold")
    ax.text(LEFT, 76, "Unpacked image size in MB after every change.", fontsize=11.5, color=kz.MUTED)
    found = {name: sizes(name) for name in STEPS}
    scale = FULL / max(max(values) for values in found.values())
    for i, (name, values) in enumerate(found.items()):
        program(ax, 132 + i * 170, name, values, scale, step, moved)
    memory = io.BytesIO()
    fig.savefig(memory, dpi=100)
    plt.close(fig)
    return Image.open(memory).convert("RGB")


def frames() -> tuple[list[Image.Image], list[int]]:
    """Pictures and how long each one stays, in milliseconds."""
    pictures, durations = [picture(0, 1)], [FIRST]
    last = len(next(iter(STEPS.values()))[1]) - 1
    for step in range(1, last + 1):
        for i in range(1, MOVE + 1):
            part = i / MOVE
            pictures.append(picture(step, part * part * (3 - 2 * part)))  # slow start and slow end
            durations.append(FRAME)
        durations[-1] = LAST if step == last else PAUSE
    return pictures, durations


def main() -> None:
    kz.use()
    pictures, durations = frames()
    both = Image.new("RGB", (WIDTH, 2 * HEIGHT))  # these two have all colours, one palette keeps the background still
    both.paste(pictures[0], (0, 0))
    both.paste(pictures[-1], (0, HEIGHT))
    palette = both.quantize(128)
    small = [p.quantize(palette=palette, dither=Image.Dither.NONE) for p in pictures]
    small[0].save(OUT, save_all=True, append_images=small[1:], duration=durations, loop=0, optimize=True)
    print(f"{OUT}: {len(small)} frames, {sum(durations) / 1000:.1f} s, {OUT.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
