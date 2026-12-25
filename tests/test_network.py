"""Tests and measurements must not stop the demonstration that a reader has started from the README."""

import re

import yaml

from dockerlabs import network, settings

COMPOSE = [settings.ROOT / "compose.yaml", *settings.LABS.glob("0*/compose.yaml")]


def test_measurements_have_their_own_project():
    names = {yaml.safe_load(file.read_text(encoding="utf-8"))["name"] for file in COMPOSE}
    assert names == {"docker-labs"}
    assert network.PROJECT not in names


def test_measurements_have_their_own_ports():
    text = "".join(file.read_text(encoding="utf-8") for file in COMPOSE)
    published = {int(port) for port in re.findall(r"127\.0\.0\.1:(?:\$\{GATEWAY_PORT:-)?(\d+)", text)}
    assert published == {8101, 8102, 8103, 8104, 8105}
    assert not published & {network.PORT, settings.PORT, settings.GIT_PORT}
