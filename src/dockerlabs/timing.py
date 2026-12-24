"""How long a rebuild takes after one changed line."""

from __future__ import annotations

import re
import shutil
import statistics
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from dockerlabs import settings
from dockerlabs.docker import build

CACHE_MOUNT = re.compile(r"--mount=type=cache,target=\S+ \\\n\s*")


def rebuild(
    context: Path,
    source: str,
    change: Callable[[str, int], str],
    *,
    file: str | Path = "Dockerfile",
    edit: Callable[[str], str] = lambda text: text,
    platform: str | None = None,
    repeats: int = settings.REPEATS,
) -> list[float]:
    """Seconds of every rebuild. Before each one `change` edits the source file, so the text is new every time.

    Only the build is timed. Loading the image into docker depends on the storage driver and is left out.
    `edit` changes the Dockerfile once, before the first build, which is not counted.
    """
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(shutil.copytree(context, Path(folder) / "context"))
        dockerfile = Path(folder) / "Dockerfile"
        dockerfile.write_text(edit((context / file).read_text(encoding="utf-8")), encoding="utf-8")
        original = (copy / source).read_text(encoding="utf-8")
        build(copy, file=dockerfile, platform=platform)
        seconds = []
        for i in range(repeats):
            text = change(original, i)
            assert text != original, f"nothing changed in {source}"
            (copy / source).write_text(text, encoding="utf-8")
            start = time.perf_counter()
            build(copy, file=dockerfile, platform=platform)
            seconds.append(time.perf_counter() - start)
        return seconds


def summary(seconds: list[float]) -> dict[str, float]:
    return {
        "median_s": round(statistics.median(seconds), 2),
        "min_s": round(min(seconds), 2),
        "max_s": round(max(seconds), 2),
        "runs": len(seconds),
    }


def appended(comment: str) -> Callable[[str, int], str]:
    """A change that adds a new comment line; `comment` is the pattern of a comment, for example '// {}'."""
    unique = time.time_ns()
    return lambda text, i: f"{text}\n{comment.format(f'change {unique} {i}')}\n"


def replaced(words: str) -> Callable[[str, int], str]:
    """A change of a text that the program shows, so that a compiler really has something to compile."""
    unique = time.time_ns()
    return lambda text, i: text.replace(words, f"{words} {unique} {i}")


def without_cache_mounts(dockerfile: str) -> str:
    text, count = CACHE_MOUNT.subn("", dockerfile)
    assert count, "no cache mount in this Dockerfile"
    return text
