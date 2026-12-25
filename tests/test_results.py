"""What must stay true in the saved numbers, whatever the day, the computer and the vulnerability database."""

import pytest

from dockerlabs import checks, docker, report, settings, size

RESULTS = {folder.name: report.load(folder) for folder in sorted(settings.LABS.glob("0*"))}
WITH_VARIANTS = [name for name, found in RESULTS.items() if "variants" in found]


def test_every_lab_has_saved_numbers():
    assert len(RESULTS) == 6
    assert len(WITH_VARIANTS) == 4


@pytest.mark.parametrize("lab", WITH_VARIANTS)
def test_the_final_image_passed_everything(lab):
    found = RESULTS[lab]
    assert checks.problems(found["smoke"]) == []
    assert found["variants"]["final"]["stops_the_gate"] == 0
    assert found["variants"]["final"]["packages"] > 0  # Trivy saw the content of the image


def test_images_for_both_processors_passed_the_gate():
    problems = RESULTS["06_pipeline"]["problems"]
    assert len(problems) == 8
    assert not any(problems.values())


def test_the_gate_stops_an_image_with_old_packages():
    assert RESULTS["01_first_image"]["variants"]["submitted"]["stops_the_gate"] > 0


def test_every_request_was_answered_and_logged_once():
    found = RESULTS["05_network"]
    third, half = found["requests"] // 3, found["requests"] // 2
    assert found["answers"]["all servers"] == {"web1": third, "web2": third, "web3": third, "failed": 0}
    assert found["log_lines"] == {"web1": third, "web2": third, "web3": third}
    assert found["answers"]["web2 stopped"] == {"web1": half, "web2": 0, "web3": half, "failed": 0}


def test_a_known_forecast_was_shown():
    assert RESULTS["04_python_service"]["known_forecast"] == "<h1>Krakow, Poland</h1><p>-3.5 °C, snow</p>"


@pytest.mark.docker
@pytest.mark.parametrize(("name", "image"), checks.IMAGES.items())
def test_building_again_gives_the_saved_size(final, name, image):
    """Alpine updates may add a little; another processor means other programs and other sizes."""
    saved = RESULTS[image.lab]
    if saved["measured"]["architecture"] != docker.environment()["architecture"]:
        pytest.skip("the sizes were measured on another processor")
    assert size.summary(final[name])["unpacked_mb"] == pytest.approx(saved["variants"]["final"]["unpacked_mb"], abs=2)
