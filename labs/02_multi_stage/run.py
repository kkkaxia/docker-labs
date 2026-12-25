"""Lab 2: a Node program in two stages. The submitted image left Node behind in the first one.

python labs/02_multi_stage/run.py            # build and measure
python labs/02_multi_stage/run.py --draw     # only the figure, from the saved numbers
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

from dockerlabs import charts, checks, docker, scan, size, timing
from dockerlabs import style as kz
from dockerlabs.variants import Variant, lab, measure

HERE = Path(__file__).parent
CHANGE = timing.appended("// {}")
VARIANTS = [
    Variant("submitted", HERE / "submitted", source="index.js", change=CHANGE),
    Variant("one stage", HERE, "steps/2_single_stage.Dockerfile"),
    Variant("final", HERE, source="server.js", change=CHANGE),
]
PORTS = {"submitted": 80, "one stage": 8080, "final": 8080}
NOTES = {
    "submitted": "nginx, Node is missing",
    "one stage": "the whole node image",
    "final": "only the node program",
}


def answers() -> dict[str, dict]:
    """Status and health of every variant. The check of the submitted image is only made more frequent."""
    found = {}
    for variant in VARIANTS:
        faster = ("--health-interval", "1s", "--health-start-period", "0s") if variant.name == "submitted" else ()
        with docker.container(variant.tag("node"), PORTS[variant.name], *faster) as name:
            answer = docker.wait()
            found[variant.name] = {"status": answer.status, "health": docker.health(name)}
    return found


def run() -> dict:
    rows = measure("node", VARIANTS)
    final = docker.image("node", "final")
    whole = scan.report(docker.image("node", "one-stage"))
    return {
        "variants": rows,
        "answers": answers(),
        "vulnerabilities_inside_npm": scan.inside(whole, "usr/local/lib/node_modules/npm/"),
        "node_file_mb": size.megabytes(size.files(final, "COPY /usr/local/bin/node")["usr/local/bin/node"]),
        "smoke": checks.smoke(final, checks.IMAGES["node"]),
    }


def draw(results: dict) -> None:
    rows = results["variants"]
    fig, ax = plt.subplots(figsize=(11.5, 3.2))
    columns = {
        "answer": {name: str(x["status"]) for name, x in results["answers"].items()},
        "known\nvulnerabilities": charts.vulnerabilities(rows),
        "with\na fix": charts.with_a_fix(rows),
        "rebuild": charts.rebuilds(rows),
    }
    charts.variants(ax, rows, NOTES, columns)
    kz.heading(
        fig,
        "The smallest image was the one that did not work",
        charts.note(rows),
        x=ax.get_position().x0,
        y=1.02,
    )
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    lab(HERE, run, draw, redraw="--draw" in sys.argv)
