"""Draws the pictures for the table in the main README, from the saved numbers.

python labs/cards.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from dockerlabs import report
from dockerlabs import style as kz

LABS = Path(__file__).parent
DOCS = LABS.parent / "docs"


def card(name: str, draw) -> None:
    fig = plt.figure(figsize=(6, 4))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, 900), ylim=(600, 0))
    ax.set_axis_off()
    draw(ax, report.load(LABS / name))
    fig.savefig(DOCS / "cards" / f"{name}.png", dpi=150)
    plt.close(fig)


def number(ax, x: float, y: float, text: str, *, size: int = 34, color: str = kz.INK, **options) -> None:
    ax.text(x, y, text, fontsize=size, fontweight="bold", color=color, **options)


def bars(ax, rows: list[tuple[str, float, str]], *, highlight: str) -> None:
    """Two or three thick bars with a large number at the end."""
    longest = max(value for _, value, _ in rows)
    height = 520 / len(rows)
    for i, (name, value, text) in enumerate(rows):
        top = 40 + height * (i + 0.28)
        color = kz.SERIES[1] if name == highlight else kz.SERIES[0]
        ax.text(60, top, name, fontsize=15, color=kz.MUTED, va="bottom")
        ax.add_patch(Rectangle((60, top + 12), max(value / longest * 520, 4), height * 0.45, color=color))
        number(ax, 60 + value / longest * 520 + 20, top + 12 + height * 0.225, text, size=26, va="center")


def first_image(ax, results: dict) -> None:
    rows = results["variants"]
    bars(
        ax,
        [(name, rows[name]["unpacked_mb"], f"{rows[name]['unpacked_mb']:.0f} MB") for name in ("submitted", "final")],
        highlight="final",
    )


def multi_stage(ax, results: dict) -> None:
    words = {502: "502 Bad Gateway", 200: "200 OK"}
    for x, name, title, color in (
        (50, "submitted", "submitted", kz.SERIES[0]),
        (465, "final", "final", kz.SERIES[1]),
    ):
        status, health = results["answers"][name].values()
        ax.add_patch(Rectangle((x, 110), 385, 380, color=kz.INK))
        ax.add_patch(Rectangle((x, 110), 385, 14, color=color))
        ax.text(x, 90, title, fontsize=15, color=kz.MUTED)
        number(ax, x + 30, 260, str(status), size=48, color="white")
        ax.text(x + 30, 330, words[status].split(" ", 1)[1], fontsize=17, color="white")
        ax.text(x + 30, 430, health, fontsize=17, color=kz.AMBER, fontfamily=kz.MONO)


def go_scratch(ax, results: dict) -> None:
    """Squares whose area is the size of the image."""
    rows = results["variants"]
    scale = 440 / rows["one stage"]["unpacked_mb"] ** 0.5
    big, small = (rows[name]["unpacked_mb"] ** 0.5 * scale for name in ("one stage", "final"))
    ax.add_patch(Rectangle((60, 90), big, big, color=kz.SERIES[0]))
    ax.add_patch(Rectangle((600, 90 + big - small), small, small, color=kz.SERIES[1]))
    number(ax, 90, 330, f"{rows['one stage']['unpacked_mb']:.0f} MB", color="white")
    ax.text(90, 385, "with the compiler", fontsize=15, color="white")
    number(ax, 600, 370, f"{rows['final']['unpacked_mb']:.1f} MB")
    ax.text(600, 425, "only the program", fontsize=15, color=kz.MUTED)


def python_service(ax, results: dict) -> None:
    """One dot per known vulnerability."""
    rows = results["variants"]
    before, after = (rows[name]["vulnerabilities"] for name in ("submitted", "final"))
    ax.text(60, 90, "submitted", fontsize=15, color=kz.MUTED)
    ax.text(540, 90, "final", fontsize=15, color=kz.MUTED)
    rows_of_16 = [(70 + 26 * (i % 16), 130 + 24 * (i // 16)) for i in range(before)]
    ax.plot(*zip(*rows_of_16, strict=True), "o", color=kz.SERIES[0], markersize=7)
    number(ax, 60, 540, str(before), size=40)
    number(ax, 540, 300, str(after), size=90, color=kz.SERIES[1])
    ax.text(215, 540, "known vulnerabilities", fontsize=15, color=kz.MUTED)


def network(ax, results: dict) -> None:
    servers = ["web1", "web2", "web3"]
    for x, title in ((60, "all servers"), (490, "web2 stopped")):
        found = results["answers"][title]
        ax.text(x, 80, title, fontsize=15, color=kz.MUTED)
        for i, name in enumerate(servers):
            left, height = x + i * 122, found[name] * 2.3
            ax.add_patch(Rectangle((left, 510 - height), 100, height, color=kz.SERIES[1 if "stopped" in title else 0]))
            number(ax, left + 50, 498 - height, str(found[name]), size=24, ha="center")
            ax.text(left + 50, 550, name, fontsize=14, ha="center")


def pipeline(ax, results: dict) -> None:
    rows = [(name, x["median_s"], f"{x['median_s']:.1f} s") for name, x in results["builds"].items()]
    bars(ax, rows, highlight="other, emulated")


def main() -> None:
    kz.use()
    (DOCS / "cards").mkdir(parents=True, exist_ok=True)
    card("01_first_image", first_image)
    card("02_multi_stage", multi_stage)
    card("03_go_scratch", go_scratch)
    card("04_python_service", python_service)
    card("05_network", network)
    card("06_pipeline", pipeline)


if __name__ == "__main__":
    main()
