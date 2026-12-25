"""Rules every finished Dockerfile keeps. The submitted ones break them, which shows that the rules catch something."""

from __future__ import annotations

import re
from pathlib import Path

PINNED = re.compile(r"[\w./-]+:\d[\w.-]*@sha256:[0-9a-f]{64}")


def instructions(dockerfile: Path) -> list[tuple[str, str]]:
    """(FROM, 'nginx:1.30 AS base') and so on; continued lines are joined and comments left out."""
    lines = [x for x in dockerfile.read_text(encoding="utf-8").splitlines() if not x.lstrip().startswith("#")]
    text = re.sub(r"\\\n\s*", "", "\n".join(lines))
    return [
        (word.upper(), rest.strip()) for word, _, rest in (x.partition(" ") for x in text.splitlines() if x.strip())
    ]


def broken(dockerfile: Path) -> list[str]:
    """Names of the rules that this Dockerfile does not keep."""
    found, stages = [], set()
    steps = instructions(dockerfile)
    for word, rest in steps:
        if word != "FROM":
            continue
        name, _, stage = rest.removeprefix("--platform=$BUILDPLATFORM ").partition(" AS ")
        if name != "scratch" and name not in stages and not PINNED.fullmatch(name):
            found.append(f"base image without a version and a digest: {name}")
        stages.add(stage)
    users = [rest.split(":")[0] for word, rest in steps if word == "USER"]
    if not users or users[-1] in ("root", "0"):
        found.append("runs as root")
    if not any(word == "HEALTHCHECK" for word, _ in steps):
        found.append("no health check")
    ignore = dockerfile.parent / ".dockerignore"
    if not ignore.exists() or ignore.read_text(encoding="utf-8").split()[0] != "*":
        found.append("the whole folder is sent to the build")
    return found
