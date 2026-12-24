"""Checks of the finished images: do they start, answer, report their health, run without root and pass the scan."""

from __future__ import annotations

import time
from dataclasses import dataclass
from urllib.parse import quote

from dockerlabs import docker, scan, settings


@dataclass(frozen=True)
class Image:
    lab: str
    port: int
    path: str
    expected: str  # text that must be in the answer


IMAGES = {
    "page": Image("01_first_image", 8080, "/", "Lab 1: first image"),
    "node": Image("02_multi_stage", 8080, "/", "Version: 1.0.0"),
    "go": Image("03_go_scratch", 8080, "/", "Version: 1.0.0"),
    "python": Image("04_python_service", 8000, "/", "<option>Warsaw</option>"),
}


def build_final(name: str, platform: str | None = None, tag: str | None = None) -> str:
    variant = f"final-{platform.split('/')[-1]}" if platform else "final"
    return docker.build(settings.LABS / IMAGES[name].lab, tag or docker.image(name, variant), platform=platform)


def smoke(tag: str, image: Image, platform: str | None = None) -> dict[str, str | int | bool]:
    """Start the image read-only and without privileges, then ask it for its page and its health."""
    options = [*docker.LOCKED_DOWN, *(("--platform", platform) if platform else ())]
    with docker.container(tag, image.port, *options) as name:
        verdict = docker.health(name)
        answer = docker.wait(image.path)
        return {
            "status": answer.status,
            "expected_text": image.expected in answer.text,
            "health": verdict,
            "user": docker.user(tag),
        }


STUB = """
import http.server, json
class Weather(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"current": {"temperature_2m": %s, "weather_code": %d}}).encode())
http.server.HTTPServer(("127.0.0.1", 9000), Weather).serve_forever()
"""


def weather(tag: str, city: str, temperature: float, code: int) -> str:
    """Page of the weather service when the forecast is known: a stub answers instead of Open-Meteo."""
    options = (*docker.LOCKED_DOWN, "--env", "WEATHER_URL=http://127.0.0.1:9000/")
    with docker.container(tag, IMAGES["python"].port, *options) as name:
        docker.wait()
        stub = docker.docker(
            "run", "--detach", "--network", f"container:{name}", tag, "python", "-c", STUB % (temperature, code)
        )
        try:
            for _ in range(50):
                answer = docker.get(f"/weather?city={quote(city)}")
                if answer.status == 200:
                    break
                time.sleep(0.1)
            return answer.text
        finally:
            docker.docker("rm", "--force", stub)


def problems(result: dict) -> list[str]:
    wanted = {"status": 200, "expected_text": True, "health": "healthy"}
    found = [f"{key} is {result[key]}, not {value}" for key, value in wanted.items() if result[key] != value]
    return found + (["runs as root"] if result["user"].split(":")[0] in ("root", "0") else [])


def check(name: str, platform: str | None = None, tag: str | None = None) -> list[str]:
    """Build one image, start it and scan it. An empty list means that it may be published."""
    built = build_final(name, platform, tag)
    return problems(smoke(built, IMAGES[name], platform)) + scan.blocking(scan.report(built))
