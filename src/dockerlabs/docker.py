"""Thin wrappers around the docker command: build, start a container, ask it over HTTP."""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

from dockerlabs import settings

LOCKED_DOWN = ("--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL", "--security-opt", "no-new-privileges")


class Answer(NamedTuple):
    status: int
    type: str
    body: bytes

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", "replace")


def docker(*args: str | Path, timeout: float = 1800, environment: dict[str, str] | None = None) -> str:
    """Run a docker command and return its output; a failure raises with the message of docker."""
    command = ["docker", *map(str, args)]
    variables = {**os.environ, **(environment or {})}
    done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, env=variables)
    if done.returncode:
        raise RuntimeError(f"docker {args[0]} failed: {done.stderr.strip()[-2000:]}")
    return done.stdout.strip()


def works(*args: str | Path) -> bool:
    return subprocess.run(["docker", *map(str, args)], capture_output=True).returncode == 0


@contextmanager
def builder() -> Iterator[None]:
    """A separate BuildKit instance, so that the build cache of other projects does not change the timings."""
    works("buildx", "rm", "--force", settings.BUILDER)
    options = ("--driver", "docker-container", "--driver-opt", f"image={settings.BUILDKIT}")
    config = ("--buildkitd-config", settings.ROOT / "buildkitd.toml")
    docker("buildx", "create", "--name", settings.BUILDER, *options, *config, "--bootstrap")
    try:
        yield
    finally:
        docker("buildx", "rm", "--force", settings.BUILDER)


def build(
    context: Path,
    tag: str | None = None,
    *,
    file: str | Path = "Dockerfile",
    platform: str | None = None,
    args: dict[str, str] | None = None,
    extra: tuple[str, ...] = (),
) -> str | None:
    """Build in the separate builder. With a tag the image goes to docker, without it only the cache is filled."""
    command = ["buildx", "build", "--builder", settings.BUILDER, "--provenance=false", "--progress=quiet"]
    for name, digest in settings.SUBMITTED_BASES.items():
        command += ["--build-context", f"{name}=docker-image://{digest}"]
    for name, value in (args or {}).items():
        command += ["--build-arg", f"{name}={value}"]
    command += ["--platform", platform] if platform else []
    command += ["--load", "--tag", tag] if tag else ["--output", "type=cacheonly"]
    docker(*command, *extra, "--file", context / file, context)
    return tag


def image(lab: str, variant: str) -> str:
    return f"{settings.PREFIX}/{lab}:{variant}"


@contextmanager
def container(tag: str, inside: int, *options: str, port: int = settings.PORT, command: tuple[str, ...] = ()):
    """Start a container with one published port, give its id and remove it afterwards."""
    name = docker("run", "--detach", "--publish", f"127.0.0.1:{port}:{inside}", *options, tag, *command)
    try:
        yield name
    finally:
        docker("rm", "--force", "--volumes", name)


def state(name: str) -> dict:
    return json.loads(docker("inspect", "--format", "{{json .State}}", name))


def health(name: str, timeout: float = 60) -> str:
    """Wait until the health check has a verdict; an image without one gives 'none'."""
    end = time.monotonic() + timeout
    while True:
        now = state(name)
        verdict = now.get("Health", {}).get("Status", "none")
        if not now["Running"]:
            return "exited"
        if verdict != "starting" or time.monotonic() > end:
            return verdict
        time.sleep(0.2)


def becomes(name: str, verdict: str, timeout: float = 90) -> bool:
    """Wait until the health check of a running container changes to this verdict."""
    end = time.monotonic() + timeout
    while state(name).get("Health", {}).get("Status") != verdict:
        if time.monotonic() > end:
            return False
        time.sleep(0.5)
    return True


def get(path: str = "/", *, port: int = settings.PORT, data: bytes | None = None, timeout: float = 10) -> Answer:
    """Answer of a local container, also when the status is an error."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return Answer(reply.status, reply.headers.get("Content-Type", ""), reply.read())
    except urllib.error.HTTPError as error:
        return Answer(error.code, error.headers.get("Content-Type", ""), error.read())


def wait(path: str = "/", *, port: int = settings.PORT, timeout: float = 30) -> Answer:
    """Like get, but gives the program time to start listening."""
    end = time.monotonic() + timeout
    while True:
        try:
            return get(path, port=port)
        except OSError:
            if time.monotonic() > end:
                raise
            time.sleep(0.1)


def user(tag: str) -> str:
    """User from the image configuration; an empty value means root."""
    return docker("image", "inspect", "--format", "{{.Config.User}}", tag) or "root"


def environment() -> dict[str, str | int]:
    """Where the numbers come from, saved next to them."""
    system = json.loads(docker("info", "--format", "{{json .}}"))
    return {
        "date": time.strftime("%Y-%m-%d"),
        "docker": system["ServerVersion"],
        "architecture": system["Architecture"],
        "cpus": system["NCPU"],
        "memory_gb": round(system["MemTotal"] / 1e9, 1),
    }
