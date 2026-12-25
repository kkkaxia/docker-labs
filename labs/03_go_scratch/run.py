"""Lab 3: a Go program, from an image with the whole compiler to an image with nothing but the program.

python labs/03_go_scratch/run.py            # build and measure
python labs/03_go_scratch/run.py --draw     # only the figure, from the saved numbers
"""

import subprocess
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import matplotlib.pyplot as plt

from dockerlabs import charts, checks, docker, settings, timing
from dockerlabs import style as kz
from dockerlabs.variants import Variant, lab, measure

HERE = Path(__file__).parent
SUBMITTED = "../steps/1_submitted_without_ssh.Dockerfile"
VARIANTS = [
    Variant("submitted", HERE / "submitted", SUBMITTED, "main.go", timing.replaced("Informacje o serwerze")),
    Variant("one stage", HERE, "steps/2_single_stage.Dockerfile"),
    Variant("Alpine", HERE, "steps/3_alpine.Dockerfile"),
    Variant("scratch", HERE, "steps/4_scratch.Dockerfile"),
    Variant("final", HERE, source="main.go", change=timing.replaced("Server information")),
]
NOTES = {
    "submitted": "nginx sends the program as a page",
    "one stage": "Alpine and the Go compiler",
    "Alpine": "Alpine and the program",
    "scratch": "only the program",
    "final": "smaller file, no root, health check",
}
CLONE = f"""
FROM golang:alpine AS build
RUN apk add --no-cache git
RUN git clone http://host.docker.internal:{settings.GIT_PORT}/bare /src
WORKDIR /src
RUN CGO_ENABLED=0 go build -o /hello .
FROM scratch
COPY --from=build /hello /hello
CMD ["/hello"]
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


def submitted_answer() -> dict:
    """What a visitor of the submitted image gets, and what its health check says about it."""
    options = ("--health-interval", "1s")
    with docker.container(docker.image("go", "submitted"), 80, *options) as name:
        answer = docker.wait()
        processes = docker.docker("top", name, "-o", "pid,comm")
        return {
            "status": answer.status,
            "type": answer.type,
            "bytes": len(answer.body),
            "starts_with_elf": answer.body.startswith(b"\x7fELF"),
            "health": docker.health(name),
            "program_runs": "app" in processes.split(),
        }


def heading(tag: str) -> str:
    with docker.container(tag, 8080):
        return docker.wait().text.split("<h1>")[1].split("</h1>")[0]


def clone_during_build() -> dict[str, str]:
    """The submitted image cloned its source in a RUN step. Push a new version, build again: which one is inside?

    The repository is served from this computer. host.docker.internal works in Docker Desktop.
    """
    tag = docker.image("go", "clone")
    with tempfile.TemporaryDirectory() as folder:
        work, bare = Path(folder) / "work", Path(folder) / "bare"
        git = lambda *args: subprocess.run(["git", *map(str, args)], check=True, capture_output=True)  # noqa: E731
        git("init", "--quiet", "--initial-branch", "main", work)
        git("clone", "--quiet", "--bare", work, bare)

        def push(title: str) -> None:
            (work / "go.mod").write_text((HERE / "go.mod").read_text())
            (work / "main.go").write_text((HERE / "main.go").read_text().replace("Server information", title))
            git("-C", work, "add", ".")
            git("-C", work, "-c", "user.name=lab", "-c", "user.email=lab@example.com", "commit", "--quiet", "-m", title)
            git("-C", work, "push", "--quiet", bare, "main")
            git("-C", bare, "update-server-info")

        server = ThreadingHTTPServer(("127.0.0.1", settings.GIT_PORT), partial(Quiet, directory=folder))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        context = Path(folder) / "context"
        context.mkdir()
        (context / "Dockerfile").write_text(CLONE)
        try:
            push("version one")
            first = heading(docker.build(context, tag))
            push("version two")
            second = heading(docker.build(context, tag))
            fresh = heading(docker.build(context, tag, extra=("--no-cache",)))
        finally:
            server.shutdown()
    return {"first build": first, "after a push": second, "after a push, without cache": fresh}


def run() -> dict:
    rows = measure("go", VARIANTS)
    final = VARIANTS[-1]
    no_mount = timing.rebuild(HERE, "main.go", final.change, edit=timing.without_cache_mounts)
    return {
        "variants": rows,
        "submitted_answer": submitted_answer(),
        "rebuild_without_cache_mount": timing.summary(no_mount),
        "clone_during_build": clone_during_build(),
        "smoke": checks.smoke(final.tag("go"), checks.IMAGES["go"]),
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
    kz.heading(fig, "A Go program needs no system around it", charts.note(rows), x=ax.get_position().x0, y=0.97)
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    lab(HERE, run, draw, redraw="--draw" in sys.argv)
