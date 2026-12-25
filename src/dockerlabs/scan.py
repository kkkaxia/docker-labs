"""Known vulnerabilities of an image, counted by Trivy.

Trivy reads an exported image and runs without network access, so it never gets the docker socket.
"""

from __future__ import annotations

import json
import tempfile
from collections import Counter
from pathlib import Path

from dockerlabs import settings, size
from dockerlabs.docker import docker

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
NO_JARS = ("--skip-files", "**/*.jar")  # Java files need a second database; nginx:latest has one from gettext
CACHE = ("--volume", f"{settings.TRIVY_VOLUME}:/root/.cache/trivy")


def update_database() -> dict[str, str]:
    """Download the current vulnerability database and give its date and the version of Trivy."""
    docker("run", "--rm", *CACHE, settings.TRIVY, "image", "--quiet", "--download-db-only")
    offline = ("run", "--rm", "--network", "none", *CACHE)
    about = json.loads(docker(*offline, settings.TRIVY, "version", "--format", "json"))
    updated = about["VulnerabilityDB"]["UpdatedAt"][:16].replace("T", " ")
    return {"trivy": about["Version"], "database": f"{updated} UTC"}


def report(tag: str) -> dict:
    """Full Trivy report of an image, as parsed JSON."""
    with tempfile.TemporaryDirectory() as folder:
        archive = size.export(tag, Path(folder) / "image.tar")
        archive.chmod(0o644)
        mount = ("--volume", f"{archive}:/image.tar:ro")
        options = ("--quiet", "--input", "/image.tar", "--skip-db-update", "--offline-scan", "--scanners", "vuln")
        return json.loads(
            docker("run", "--rm", "--network", "none", *CACHE, *mount, settings.TRIVY, "image", *options, *NO_JARS,
                   "--list-all-pkgs", "--format", "json")
        )  # fmt: skip


def count(found: dict) -> dict:
    """Vulnerabilities by severity, and the number of packages Trivy recognised: 0 of 0 would prove nothing."""
    results = found.get("Results") or []
    issues = [v for r in results for v in r.get("Vulnerabilities") or []]
    by_severity = Counter(v["Severity"] for v in issues)
    system = found.get("Metadata", {}).get("OS") or {}
    return {
        "system": f"{system['Family']} {system['Name']}" if system else "none",
        "packages": sum(len(r.get("Packages") or []) for r in results),
        "vulnerabilities": len(issues),
        "with_a_fix": sum(bool(v.get("FixedVersion")) for v in issues),
        "high_or_critical": sum(by_severity[s] for s in settings.GATE),
        "stops_the_gate": len(blocking(found)),
    }


def blocking(found: dict) -> list[str]:
    """Vulnerabilities that stop a publication: serious ones for which a fixed version exists."""
    issues = [v for r in found.get("Results") or [] for v in r.get("Vulnerabilities") or []]
    serious = [v for v in issues if v["Severity"] in settings.GATE and v.get("FixedVersion")]
    return sorted({f"{v['PkgName']} {v['InstalledVersion']}: {v['VulnerabilityID']}" for v in serious})


def inside(found: dict, folder: str) -> int:
    """How many vulnerabilities belong to packages installed under this folder."""
    issues = [v for r in found.get("Results") or [] for v in r.get("Vulnerabilities") or []]
    return sum((v.get("PkgPath") or "").startswith(folder) for v in issues)
