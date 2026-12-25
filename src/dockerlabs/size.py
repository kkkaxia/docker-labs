"""Size of an image counted from its layers.

`docker images` shows different numbers depending on the storage driver. Here the image is exported with `docker save`
and every layer is measured, so the result is the same on every computer.
"""

from __future__ import annotations

import gzip
import json
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

GZIP = b"\x1f\x8b"


@dataclass(frozen=True)
class Layer:
    digest: str  # of the unpacked content, equal for equal layers of two images
    unpacked: int
    packed: int
    command: str


def export(tag: str, target: Path) -> Path:
    subprocess.run(["docker", "save", "--output", str(target), tag], check=True, capture_output=True)
    return target


def layers(tag: str) -> list[Layer]:
    with tempfile.TemporaryDirectory() as folder:
        return read_layers(export(tag, Path(folder) / "image.tar"))


def read_layers(archive: Path) -> list[Layer]:
    with tarfile.open(archive) as tar:
        manifest = json.load(tar.extractfile("manifest.json"))[0]
        config = json.load(tar.extractfile(manifest["Config"]))
        commands = [h.get("created_by", "") for h in config["history"] if not h.get("empty_layer")]
        found = []
        for name, digest, command in zip(manifest["Layers"], config["rootfs"]["diff_ids"], commands, strict=True):
            blob = tar.extractfile(name).read()
            packed = blob.startswith(GZIP)
            found.append(
                Layer(
                    digest=digest,
                    unpacked=len(gzip.decompress(blob)) if packed else len(blob),
                    packed=len(blob) if packed else len(gzip.compress(blob, 6)),
                    command=command,
                )
            )
    return found


def files(tag: str, command: str) -> dict[str, int]:
    """Path and size of every file in the first layer whose command contains the given text."""
    with tempfile.TemporaryDirectory() as folder:
        archive = export(tag, Path(folder) / "image.tar")
        number = next(i for i, layer in enumerate(read_layers(archive)) if command in layer.command)
        with tarfile.open(archive) as tar:
            name = json.load(tar.extractfile("manifest.json"))[0]["Layers"][number]
            with tarfile.open(fileobj=tar.extractfile(name)) as content:
                return {x.name: x.size for x in content if x.isfile()}


def megabytes(size: int) -> float:
    return round(size / 1e6, 1)


def summary(tag: str) -> dict[str, float | int]:
    parts = layers(tag)
    return {
        "unpacked_mb": megabytes(sum(x.unpacked for x in parts)),
        "download_mb": megabytes(sum(x.packed for x in parts)),
        "layers": len(parts),
    }
