"""Lab 1: one static page in five images. What every step changes is listed on the page.

python labs/01_first_image/run.py            # build and measure
python labs/01_first_image/run.py --draw     # only the figure, from the saved numbers
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

from dockerlabs import charts, checks, docker, timing
from dockerlabs import style as kz
from dockerlabs.variants import Variant, lab, measure

HERE = Path(__file__).parent
CHANGE = timing.appended("<!-- {} -->")
VARIANTS = [
    Variant("submitted", HERE / "submitted", source="index.html", change=CHANGE),
    Variant("tidy apt", HERE, "steps/2_tidy_apt.Dockerfile"),
    Variant("Alpine", HERE, "steps/3_alpine.Dockerfile"),
    Variant("nginx", HERE, "steps/4_nginx.Dockerfile"),
    Variant("final", HERE, source="index.html", change=CHANGE),
]
NOTES = {
    "submitted": "Ubuntu, apt upgrade, Apache",
    "tidy apt": "no upgrade, no extra packages",
    "Alpine": "Apache on Alpine Linux",
    "nginx": "nginx instead of Apache",
    "final": "apk upgrade, no root, health check",
}


def ports() -> dict[str, int]:
    """The submitted image declares port 8080. Which port answers?"""
    found = {}
    for port in (80, 8080):
        with docker.container(docker.image("page", "submitted"), port) as name:
            docker.docker("exec", name, "sh", "-c", "sleep 2")
            try:
                found[str(port)] = docker.get().status
            except OSError:
                found[str(port)] = 0  # nothing listens there
    return found


def run() -> dict:
    rows = measure("page", VARIANTS)
    final = docker.image("page", "final")
    return {"variants": rows, "submitted_ports": ports(), "smoke": checks.smoke(final, checks.IMAGES["page"])}


def draw(results: dict) -> None:
    rows = results["variants"]
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    columns = {
        "known\nvulnerabilities": charts.vulnerabilities(rows),
        "with\na fix": charts.with_a_fix(rows),
        "rebuild": charts.rebuilds(rows),
    }
    charts.variants(ax, rows, NOTES, columns)
    kz.heading(
        fig,
        "Alpine instead of Ubuntu saves the most",
        charts.note(rows),
        x=ax.get_position().x0,
        y=0.97,
    )
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    lab(HERE, run, draw, redraw="--draw" in sys.argv)
