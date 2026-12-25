"""Reads a GitHub Actions workflow and names the steps that could publish an image that failed the check."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

SCANNER = "aquasecurity/trivy-action"
CHECK = "python -m dockerlabs check"
PUBLISHING = re.compile(r"docker (image )?push|imagetools create|--push\b|skopeo copy|crane (push|copy)")
SHELL = re.compile(r"[|&;<>`!]|\$\(")  # anything that can hide the exit code of a command


def read(workflow: Path) -> dict:
    return yaml.safe_load(workflow.read_text(encoding="utf-8"))


def steps(workflow: Path) -> list[dict]:
    return [step for job in read(workflow)["jobs"].values() for step in job["steps"]]


def publishes(step: dict) -> bool:
    built = "build-push-action" in step.get("uses", "") and step.get("with", {}).get("push", False) is not False
    return built or bool(PUBLISHING.search(step.get("run", "")))


def stops(step: dict) -> bool:
    """Does this step check the image and end the job when something is wrong?"""
    if "if" in step or step.get("continue-on-error") or "shell" in step:
        return False
    if SCANNER in step.get("uses", ""):
        return str(step.get("with", {}).get("exit-code")) == "1"
    script = step.get("run", "").replace("\\\n", " ").strip()
    return script.startswith(CHECK) and "\n" not in script and not SHELL.search(script)


def unguarded(workflow: Path) -> list[str]:
    """Publishing steps without a check before them, in the same job or in a job that this one needs."""
    jobs = read(workflow)["jobs"]

    def checked(name: str) -> bool:
        """The whole job runs only after a successful check, or contains one."""
        return not jobs[name].get("continue-on-error") and any(map(stops, jobs[name]["steps"])) or before(name)

    def before(name: str) -> bool:
        """A job with its own condition may run even when a needed job has failed."""
        needed = jobs[name].get("needs", [])
        return "if" not in jobs[name] and any(map(checked, [needed] if isinstance(needed, str) else needed))

    found = []
    for name, job in jobs.items():
        safe = before(name)
        for step in job["steps"]:
            conditional = "if" in step
            if publishes(step) and (conditional or not safe):
                found.append(step.get("name") or step.get("uses") or step["run"])
            safe = safe or stops(step)
    return found


def may_publish(workflow: Path) -> list[str]:
    """Jobs that may write to the registry. Without a list of its own a job gets the permissions of the workflow."""
    whole = read(workflow)
    allowed = {name: job.get("permissions", whole.get("permissions", {})) for name, job in whole["jobs"].items()}
    return [name for name, rights in allowed.items() if rights == "write-all" or "write" in _packages(rights)]


def _packages(rights: dict | str) -> str:
    return rights.get("packages", "none") if isinstance(rights, dict) else rights


def triggers(workflow: Path) -> dict:
    """The 'on' section; YAML 1.1 reads the bare word on as true."""
    return read(workflow)[True]
