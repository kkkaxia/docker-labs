"""Builds the images, starts them and asks for the answer. Run with: pytest -m docker"""

import shutil
import subprocess

import pytest

from dockerlabs import checks, docker, network, settings

pytestmark = pytest.mark.docker


@pytest.mark.parametrize("name", checks.IMAGES)
def test_a_finished_image_answers_without_root_on_a_read_only_disk(final, name):
    assert checks.problems(checks.smoke(final[name], checks.IMAGES[name])) == []


@pytest.mark.parametrize(
    ("temperature", "code", "expected"),
    [
        (-3.5, 73, "-3.5 °C, snow"),
        (21.0, 0, "21.0 °C, clear"),
        (12.0, 3, "12.0 °C, overcast"),
        (-0.5, 66, "-0.5 °C, freezing rain"),
        (0.5, 85, "0.5 °C, snow showers"),
    ],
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


OFTEN = ("--health-interval", "1s", "--health-start-period", "0s")
SPOILED = {  # lab, file, what the program sends, what it sends in the test; the status stays 200 except in node
    "node": (
        "server.js",
        '  response.setHeader("Content-Type"',
        '  response.statusCode = 500;\n  response.setHeader("Content-Type"',
    ),
    "go": ("main.go", 'fmt.Fprintf(w, "<h1>Server information</h1>', 'fmt.Fprintf(w, "<h1>Something else</h1>'),
    "python": ("app.py", "<option>{name}</option>", "<option></option>"),
}


@pytest.mark.parametrize("name", SPOILED)
def test_a_program_that_sends_a_wrong_page_is_unhealthy(builder, tmp_path, name):
    file, old, new = SPOILED[name]
    context = shutil.copytree(settings.LABS / checks.IMAGES[name].lab, tmp_path / "context")
    text = (context / file).read_text(encoding="utf-8")
    assert text.count(old) == 1
    (context / file).write_text(text.replace(old, new), encoding="utf-8")
    if name == "node":  # its own test would not let this version through
        (context / "server.test.js").write_text("")
    tag = docker.build(context, docker.image("test", f"spoiled-{name}"))
    with docker.container(tag, checks.IMAGES[name].port, *docker.LOCKED_DOWN, *OFTEN) as container:
        assert docker.wait().status == (500 if name == "node" else 200)
        assert docker.health(container) == "unhealthy"


@pytest.mark.parametrize("image", ["page", "web"])
def test_a_program_file_in_place_of_the_page_is_unhealthy(final, tmp_path, image):
    """The mistake of the submitted Go image: nginx answers 200 and sends an ELF file."""
    network.build_images()
    (tmp_path / "index.html").write_bytes(b"\x7fELF" + bytes(1000))
    (tmp_path / "index.html").chmod(0o644)
    tmp_path.chmod(0o755)
    mount = f"type=bind,source={tmp_path},target=/usr/share/nginx/html,readonly"
    tag = {"page": final["page"], "web": docker.image("network-web", "final")}[image]
    with docker.container(tag, 8080, "--mount", mount, *OFTEN) as container:
        assert docker.wait().body.startswith(b"\x7fELF")
        assert docker.health(container) == "unhealthy"


def test_the_gateway_is_unhealthy_when_no_server_is_left(builder):
    network.build_images()
    with network.running():
        gateway = network.compose("ps", "--quiet", "gateway")
        network.compose("stop", "web2")
        assert network.ask(1)["failed"] == 0
        network.compose("stop", *network.SERVERS)
        assert docker.get(port=network.PORT).status in (502, 504)  # refused at once, or no answer in time
        assert docker.becomes(gateway, "unhealthy")
        network.compose("start", *network.SERVERS)
        assert docker.becomes(gateway, "healthy")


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
