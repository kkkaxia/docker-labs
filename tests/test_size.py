"""The size is checked on archives and images whose content is known to the byte."""

import gzip
import io
import json
import tarfile

import pytest

from dockerlabs import docker, size


def add(tar: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    tar.addfile(info, io.BytesIO(data))


@pytest.mark.parametrize("packed", [True, False])
def test_layers_are_counted_unpacked(tmp_path, packed):
    first, second = b"a" * 50_000, b"b" * 7_000
    archive = tmp_path / "image.tar"
    history = [{"created_by": "ADD"}, {"created_by": "ENV", "empty_layer": True}, {"created_by": "COPY"}]
    with tarfile.open(archive, "w") as tar:
        add(tar, "manifest.json", json.dumps([{"Config": "config", "Layers": ["1", "2"]}]).encode())
        add(tar, "config", json.dumps({"history": history, "rootfs": {"diff_ids": ["x", "y"]}}).encode())
        add(tar, "1", gzip.compress(first) if packed else first)
        add(tar, "2", gzip.compress(second) if packed else second)
    layers = size.read_layers(archive)
    assert [(x.command, x.unpacked) for x in layers] == [("ADD", 50_000), ("COPY", 7_000)]
    assert all(x.packed < 1_000 for x in layers)


@pytest.mark.docker
def test_a_file_deleted_in_a_later_layer_still_takes_space(builder, tmp_path):
    (tmp_path / "big").write_bytes(b"0" * 5_000_000)
    base = (docker.settings.LABS / "03_go_scratch" / "steps" / "3_alpine.Dockerfile").read_text()
    alpine = next(line for line in base.splitlines() if line.startswith("FROM alpine"))
    (tmp_path / "Dockerfile").write_text(f"{alpine}\nCOPY big /big\nRUN rm /big\n")
    (tmp_path / "scratch.Dockerfile").write_text("FROM scratch\nCOPY big /big\n")
    tag = docker.build(tmp_path, docker.image("test", "deleted"))
    only = docker.build(tmp_path, docker.image("test", "scratch"), file="scratch.Dockerfile")
    system, copied, removed = size.layers(tag)
    assert 5_000_000 <= copied.unpacked < 5_010_000
    assert removed.unpacked < 10_000
    assert size.files(tag, "COPY big") == {"big": 5_000_000}
    assert [x.unpacked for x in size.layers(only)] == [copied.unpacked]
    docker.docker("image", "rm", tag, only)
