"""Size, vulnerabilities and rebuild time of several variants of one image, measured in the same way."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from dockerlabs import docker, scan, size, timing


@dataclass(frozen=True)
class Variant:
    name: str  # as it appears in results.json and on the figure
    context: Path
    file: str = "Dockerfile"
    source: str | None = None  # file edited before every timed rebuild
    change: Callable[[str, int], str] | None = None
    edit: Callable[[str], str] = lambda text: text

    def tag(self, lab: str) -> str:
        return docker.image(lab, self.name.replace(" ", "-").replace(",", ""))


def measure(lab: str, variants: list[Variant]) -> dict[str, dict]:
    """One row per variant. The images stay in docker, so a lab can also start them."""
    rows = {}
    for variant in variants:
        tag = docker.build(variant.context, variant.tag(lab), file=variant.file)
        rows[variant.name] = {**size.summary(tag), "user": docker.user(tag), **scan.count(scan.report(tag))}
    for variant in variants:
        if variant.source:
            seconds = timing.rebuild(
                variant.context, variant.source, variant.change, file=variant.file, edit=variant.edit
            )
            rows[variant.name]["rebuild"] = timing.summary(seconds)
    return rows


def _load() -> float:
    """How many processes wanted a processor in the last minute. Other work on the computer makes builds slower."""
    return round(os.getloadavg()[0], 1)


def lab(folder: Path, measure: Callable[[], dict], draw: Callable[[dict], None], *, redraw: bool) -> None:
    """Measure, save the numbers and draw them; with redraw only draw the saved numbers again."""
    from dockerlabs import report
    from dockerlabs import style as kz

    if not redraw:
        measured = {**docker.environment(), **scan.update_database(), "load_before": _load()}
        with docker.builder():
            results = measure()
        report.save(folder, {"measured": {**measured, "load_after": _load()}, **results})
    kz.use()
    draw(report.load(folder))
