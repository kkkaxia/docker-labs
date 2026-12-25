"""Lab 4: a weather form in FastAPI. What the second stage saves, and what a smaller base image saves.

python labs/04_python_service/run.py            # build and measure
python labs/04_python_service/run.py --draw     # only the figure, from the saved numbers
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

from dockerlabs import charts, checks, docker, size, timing
from dockerlabs import style as kz
from dockerlabs.variants import Variant, lab, measure

HERE = Path(__file__).parent
SUBMITTED = HERE / "submitted"
CHANGE = timing.appended("# {}")
VARIANTS = [
    Variant("one stage", SUBMITTED, "../steps/0_single_stage.Dockerfile"),
    Variant("submitted", SUBMITTED, source="app/main.py", change=CHANGE),
    Variant("fewer packages", HERE, "steps/2_fewer_packages.Dockerfile"),
    Variant("Alpine", HERE, "steps/3_alpine.Dockerfile"),
    Variant("final", HERE, source="app.py", change=CHANGE),
]
NOTES = {
    "one stage": "submitted, no second stage",
    "submitted": "two stages, Debian, root",
    "fewer packages": "one stage, no pip cache",
    "Alpine": "Alpine Linux instead of Debian",
    "final": "apk upgrade, no pip, no root",
}


def code_first(dockerfile: str) -> str:
    """The usual mistake: the program is copied before the packages are installed."""
    copy = "COPY app.py .\n"
    install = "COPY requirements.txt /tmp/requirements.txt\n"
    assert copy in dockerfile and install in dockerfile
    return dockerfile.replace(copy, "").replace(install, f"COPY app.py /app/\n{install}")


def second_stage() -> dict[str, float]:
    """What stays behind in the first stage of the submitted image, in MB."""
    found = size.files(docker.image("python", "one-stage"), "pip install")
    cache = sum(n for name, n in found.items() if name.startswith("root/.cache/"))
    bytecode = sum(n for name, n in found.items() if name.startswith("usr/local/") and name.endswith(".pyc"))
    return {"pip_cache_mb": size.megabytes(cache), "bytecode_of_python_and_pip_mb": size.megabytes(bytecode)}


def markup_injection() -> dict[str, bool]:
    """Does a tag sent in the form come back as a tag?"""
    sent = "<script>alert(1)</script>"
    with docker.container(docker.image("python", "submitted"), 8000):
        docker.wait()
        old = docker.get("/select_city", data=b"country=%3Cscript%3Ealert(1)%3C%2Fscript%3E").text
    with docker.container(docker.image("python", "final"), 8000):
        docker.wait()
        new = docker.get("/weather?city=%3Cscript%3Ealert(1)%3C%2Fscript%3E").text
    return {"submitted": sent in old, "final": sent in new}


def run() -> dict:
    rows = measure("python", VARIANTS)
    final = docker.image("python", "final")
    page = checks.weather(final, "Krakow", -3.5, 73)
    return {
        "variants": rows,
        "left_in_the_first_stage": second_stage(),
        "rebuild_with_code_copied_first": timing.summary(timing.rebuild(HERE, "app.py", CHANGE, edit=code_first)),
        "returns_markup_from_the_form": markup_injection(),
        "known_forecast": page.split("<body>")[1].split("</body>")[0],
        "smoke": checks.smoke(final, checks.IMAGES["python"]),
    }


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
        "The second stage saves little, the base image a lot",
        charts.note(rows),
        x=ax.get_position().x0,
        y=0.97,
    )
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    lab(HERE, run, draw, redraw="--draw" in sys.argv)
