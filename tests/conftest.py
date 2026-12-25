import matplotlib
import pytest

from dockerlabs import checks, docker

matplotlib.use("Agg")


@pytest.fixture(scope="session")
def builder():
    with docker.builder():
        yield


@pytest.fixture(scope="session")
def final(builder) -> dict[str, str]:
    """Tags of the four finished images, built for this computer."""
    return {name: checks.build_final(name) for name in checks.IMAGES}
