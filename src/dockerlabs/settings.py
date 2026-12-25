"""All parameters in one place: ports, pinned images and the number of repeated measurements."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABS = ROOT / "labs"

BUILDER = f"docker-labs-{os.getpid()}"  # two runs at the same time do not share a builder
BUILDKIT = "mirror.gcr.io/moby/buildkit:v0.35.2@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c"
PREFIX = "docker-labs"  # images are called docker-labs/<name>:<variant>
PORT = 8100  # one container at a time is measured on this port
GIT_PORT = 8109
REPEATS = 7  # timed rebuilds per variant, the first build is not counted

TRIVY = "ghcr.io/aquasecurity/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"
TRIVY_VOLUME = "docker-labs-trivy"  # keeps the vulnerability database between scans
GATE = ("HIGH", "CRITICAL")  # a fixable vulnerability of this severity stops the publication

# The submitted Dockerfiles use tags such as "latest". These digests are what the tags meant on 24 December 2026,
# so the "before" numbers can be measured again without editing the submitted files.
SUBMITTED_BASES = {
    "ubuntu:latest": "ubuntu@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd",
    "nginx:latest": "nginx@sha256:d7651a0bea498cc758e97b83fd83bfd43971169f4a5ef8009ccda1cec48813e7",
    "nginx:alpine": "nginx@sha256:25a0ee122bb000ec1286aa01f6dd34c8e01fb1a2c730e723398c513093cdc2c8",
    "node:alpine": "node@sha256:5f34ae846dc28d3666d2929d94301a3cf79ca946c36f467525ee869dfb171e33",
    "golang:alpine": "golang@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa",
    "python:3.12-slim": "python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76",
}
