"""Lab 5: three web servers behind one gateway, started with docker compose."""

from __future__ import annotations

import re
import subprocess
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager

from dockerlabs import docker, settings

COMPOSE = settings.LABS / "05_network" / "compose.yaml"
PORT = 8105
SERVERS = ("web1", "web2", "web3")
NAME = re.compile(r"Answer from (\w+)")


def compose(*args: str) -> str:
    return docker.docker("compose", "--file", COMPOSE, *args)


def build_images() -> None:
    for target in ("web", "gateway"):
        docker.build(COMPOSE.parent, docker.image(f"network-{target}", "final"), extra=("--target", target))


@contextmanager
def running() -> Iterator[None]:
    """All four containers with new, empty log volumes."""
    compose("down", "--volumes")
    compose("up", "--detach", "--wait", "--no-build")
    try:
        yield
    finally:
        compose("down", "--volumes")


def ask(times: int) -> dict[str, int]:
    """Send requests to the gateway and count which server answered. Anything but a 200 is counted as 'failed'."""
    found = Counter()
    for _ in range(times):
        answer = docker.get(port=PORT)
        name = NAME.search(answer.text)
        found[name[1] if answer.status == 200 and name else "failed"] += 1
    return {name: found[name] for name in (*SERVERS, "failed")}


def logged() -> dict[str, int]:
    """Lines in the access log of every server, read from its volume. A stopped server is skipped."""
    lines = {}
    for name in SERVERS:
        if compose("ps", "--quiet", name):
            lines[name] = int(compose("exec", "--no-TTY", name, "wc", "-l", "/logs/access.log").split()[0])
    return lines


def reaches(service: str, url: str) -> bool:
    """Can this container open the address?"""
    command = ["docker", "compose", "--file", str(COMPOSE), "exec", "--no-TTY", service]
    done = subprocess.run([*command, "wget", "-q", "-T", "3", "-O", "/dev/null", url], capture_output=True)
    return done.returncode == 0
