"""Lab 5: three web servers behind a gateway. The number of requests is known, so the logs have to agree with it.

python labs/05_network/run.py            # start the containers and measure
python labs/05_network/run.py --draw     # only the figure, from the saved numbers
"""

import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt

from dockerlabs import docker, network, scan, settings, size
from dockerlabs import style as kz
from dockerlabs.variants import lab

HERE = Path(__file__).parent
REQUESTS = 300


def submitted_page() -> dict:
    """The page of web1 as it was handed in, served in the same way: nginx:latest with a folder mounted into it."""
    tag = f"mirror.gcr.io/library/{settings.SUBMITTED_BASES['nginx:latest']}"
    docker.docker("pull", "--quiet", tag)
    mount = f"type=bind,source={HERE / 'submitted' / 'web1'},target=/usr/share/nginx/html,readonly"
    with docker.container(tag, 80, "--mount", mount):
        answer = docker.wait()
    return {
        "image": size.summary(tag) | scan.count(scan.report(tag)),
        "type": answer.type,
        "bytes": len(answer.body),
        "found_as_utf8": "web1" in answer.text,
        "found_as_utf16": "web1" in answer.body.decode("utf-16"),
        "bytes_in_utf8": len(answer.body.decode("utf-16").encode()),
    }


def run() -> dict:
    submitted = submitted_page()
    network.build_images()
    web = docker.image("network-web", "final")
    with network.running():
        answers = {"all servers": network.ask(REQUESTS)}
        lines = network.logged()
        reach = {
            "web1 to the internet": network.reaches("web1", "http://example.com"),
            "gateway to the internet": network.reaches("gateway", "http://example.com"),
            "web1 to web2": network.reaches("web1", "http://web2:8080/"),
        }
        network.compose("stop", "web2")
        start = time.perf_counter()
        answers["web2 stopped"] = network.ask(REQUESTS)
        seconds = time.perf_counter() - start
    return {
        "requests": REQUESTS,
        "answers": answers,
        "log_lines": lines,
        "reaches": reach,
        "seconds_with_web2_stopped": round(seconds, 1),
        "image": size.summary(web) | {"user": docker.user(web)} | scan.count(scan.report(web)),
        "submitted": submitted,
    }


def draw(results: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 3), sharex=True)
    names = [*network.SERVERS, "failed"]
    for ax, (title, found) in zip(axes, results["answers"].items(), strict=True):
        kz.hbar(ax, names, [found[name] for name in names])
        ax.set_title(title, loc="left", fontsize=12, color=kz.MUTED)
    axes[0].set_xlim(0, 180)
    x = axes[0].get_position().x0 - 0.05
    note = f"Which server answered {results['requests']} requests sent to the gateway one after another."
    kz.heading(fig, "One server stopped, no request lost", note, x=x, y=1.03)
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    lab(HERE, run, draw, redraw="--draw" in sys.argv)
