"""Lab 6: what has to happen before an image is published, and how long a build for another processor takes.

python labs/06_pipeline/run.py            # build and measure
python labs/06_pipeline/run.py --draw     # only the figure, from the saved numbers
"""

import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt

from dockerlabs import checks, docker, pipeline, scan, settings, size, timing
from dockerlabs import style as kz
from dockerlabs.variants import lab

HERE = Path(__file__).parent
WORKFLOWS = {
    "submitted": HERE / "submitted" / ".github" / "workflows" / "build.yml",
    "release": settings.ROOT / ".github" / "workflows" / "release.yml",
}
PLATFORMS = ("linux/amd64", "linux/arm64")


def submitted_image() -> dict:
    """The image that the submitted workflow published: is it safe for the scanner, and does it start?"""
    tag = docker.build(HERE / "submitted", docker.image("pipeline", "submitted"))
    done = subprocess.run(["docker", "run", "--rm", tag], capture_output=True, text=True, timeout=60)
    found = scan.report(tag)
    return {
        **size.summary(tag),
        **scan.count(found),
        "exit_code": done.returncode,
        "last_line": done.stderr.strip().splitlines()[-1],
    }


def emulated(dockerfile: str) -> str:
    """The compiler itself runs on the target platform, which this computer has to emulate."""
    changed = timing.without_cache_mounts(dockerfile).replace("--platform=$BUILDPLATFORM ", "")
    assert "BUILDPLATFORM" not in changed
    return changed


def builds(architecture: str) -> dict[str, dict]:
    """Rebuild of the Go image without the cache mount: for this processor and, in two ways, for the other one."""
    native, other = PLATFORMS if architecture in ("x86_64", "amd64") else reversed(PLATFORMS)
    context, change = settings.LABS / "03_go_scratch", timing.replaced("Server information")
    ways = {
        "this processor": (native, timing.without_cache_mounts),
        "other, cross-compiled": (other, timing.without_cache_mounts),
        "other, emulated": (other, emulated),
    }
    found = {}
    for name, (platform, edit) in ways.items():
        seconds = timing.rebuild(context, "main.go", change, edit=edit, platform=platform)
        found[name] = {"platform": platform, **timing.summary(seconds)}
    return found


def run() -> dict:
    return {
        "published_without_a_check": {name: pipeline.unguarded(file) for name, file in WORKFLOWS.items()},
        "submitted_image": submitted_image(),
        "problems": {
            f"{name} {platform}": checks.check(name, platform) for name in checks.IMAGES for platform in PLATFORMS
        },
        "builds": builds(docker.environment()["architecture"]),
    }


def draw(results: dict) -> None:
    fig, ax = plt.subplots(figsize=(11.5, 2.6))
    rows = results["builds"]
    kz.hbar(ax, rows, [x["median_s"] for x in rows.values()], highlight=["other, emulated"], fmt="{:.1f} s")
    target = rows["other, emulated"]["platform"]
    kz.heading(
        fig,
        "Cross-compiling takes no extra time, emulation does",
        "Rebuild of the Go image after one changed line, no cache mount, not loaded into Docker. "
        f"Median of {rows['this processor']['runs']}, the other processor is {target}.",
        x=ax.get_position().x0 - 0.13,
        y=1.0,
    )
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    lab(HERE, run, draw, redraw="--draw" in sys.argv)
