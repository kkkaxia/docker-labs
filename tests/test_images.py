"""Builds the images, starts them and asks for the answer. Run with: pytest -m docker"""

import subprocess

import pytest

from dockerlabs import checks, docker, network, settings

pytestmark = pytest.mark.docker


@pytest.mark.parametrize("name", checks.IMAGES)
def test_a_finished_image_answers_without_root_on_a_read_only_disk(final, name):
    assert checks.problems(checks.smoke(final[name], checks.IMAGES[name])) == []


@pytest.mark.parametrize(
    ("temperature", "code", "expected"), [(-3.5, 73, "-3.5 °C, snow"), (21.0, 0, "21.0 °C, clear")]
)
def test_the_weather_page_shows_a_known_forecast(final, temperature, code, expected):
    assert f"<h1>Krakow, Poland</h1><p>{expected}</p>" in checks.weather(final["python"], "Krakow", temperature, code)


def test_the_weather_form_does_not_return_markup(final):
    with docker.container(final["python"], 8000):
        docker.wait()
        answer = docker.get("/weather?city=%3Cb%3Ex%3C%2Fb%3E")
    assert answer.status == 404
    assert "&lt;b&gt;x&lt;/b&gt;" in answer.text


def test_the_go_health_check_notices_a_server_that_is_not_there(final):
    done = subprocess.run(["docker", "run", "--rm", final["go"], "-health"], capture_output=True)
    assert done.returncode == 1


def test_the_submitted_node_image_has_no_program_behind_nginx(builder):
    tag = docker.build(settings.LABS / "02_multi_stage" / "submitted", docker.image("node", "submitted"))
    with docker.container(tag, 80):
        assert docker.wait().status == 502


def test_the_submitted_pipeline_image_does_not_start(builder):
    tag = docker.build(settings.LABS / "06_pipeline" / "submitted", docker.image("pipeline", "submitted"))
    done = subprocess.run(["docker", "run", "--rm", tag], capture_output=True, text=True, timeout=60)
    assert done.returncode == 1
    assert "No module named 'app'" in done.stderr


def test_the_gateway_shares_requests_and_survives_a_stopped_server(builder):
    network.build_images()
    with network.running():
        assert network.ask(30) == {"web1": 10, "web2": 10, "web3": 10, "failed": 0}
        assert network.logged() == {"web1": 10, "web2": 10, "web3": 10}
        assert network.reaches("web1", "http://web2:8080/")
        assert not network.reaches("web1", "http://example.com")
        network.compose("stop", "web2")
        assert network.ask(30) == {"web1": 15, "web2": 0, "web3": 15, "failed": 0}
