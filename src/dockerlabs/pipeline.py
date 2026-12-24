"""Reads a GitHub Actions workflow and says whether an image is checked before it is published."""

from __future__ import annotations

from pathlib import Path

import yaml

CHECKS = ("trivy", "dockerlabs check")


def steps(workflow: Path) -> list[dict]:
    jobs = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]
    return [step for job in jobs.values() for step in job["steps"]]


def publishes(step: dict) -> bool:
    built = "build-push-action" in step.get("uses", "") and step.get("with", {}).get("push") is True
    return built or "docker push" in step.get("run", "")


def checks(step: dict) -> bool:
    return any(name in f"{step.get('uses', '')} {step.get('run', '')}" for name in CHECKS)


def order(workflow: Path) -> list[str]:
    """The steps that matter, in the order in which they run: 'check' and 'publish'."""
    found = []
    for step in steps(workflow):
        if checks(step):
            found.append("check")
        if publishes(step):
            found.append("publish")
    return found


def triggers(workflow: Path) -> dict:
    """The 'on' section; YAML 1.1 reads the bare word on as true."""
    return yaml.safe_load(workflow.read_text(encoding="utf-8"))[True]
