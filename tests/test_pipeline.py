import re

import pytest

from dockerlabs import checks, pipeline, settings

WORKFLOWS = settings.ROOT / ".github" / "workflows"
RELEASE = WORKFLOWS / "release.yml"
SUBMITTED = settings.LABS / "06_pipeline" / "submitted" / ".github" / "workflows" / "build.yml"
PUBLISH = "Publish every image under one name for both processors"
CHECK = '--registry "$REGISTRY" --version "$GITHUB_REF_NAME"'


def test_the_submitted_workflow_published_before_the_scan():
    assert pipeline.unguarded(SUBMITTED) == ["Build and push image"]


def test_the_release_publishes_only_after_the_check_and_only_for_a_tag():
    assert any(map(pipeline.publishes, pipeline.steps(RELEASE)))
    assert pipeline.unguarded(RELEASE) == []
    assert pipeline.triggers(RELEASE) == {"push": {"tags": ["v*"]}}


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (CHECK, f"{CHECK} || true"),
        (CHECK, f"{CHECK}; true"),
        (CHECK, f"{CHECK} | tee log"),
        ("run: python -m dockerlabs", "run: '! python -m dockerlabs"),
        ("run: python -m dockerlabs", "continue-on-error: true\n        run: python -m dockerlabs"),
        ("run: python -m dockerlabs", "if: github.actor == 'x'\n        run: python -m dockerlabs"),
        ("run: python -m dockerlabs", "run: echo python -m dockerlabs"),
        ("    needs: check\n", ""),
        ("    needs: check\n", "    needs: check\n    if: always()\n"),
        ("  check:\n    runs-on", "  check:\n    continue-on-error: true\n    runs-on"),
    ],
)
def test_ways_around_the_check_are_noticed(tmp_path, old, new):
    text = RELEASE.read_text(encoding="utf-8")
    assert text.count(old) == 1
    changed = text.replace(old, new)
    if "'! " in new:
        changed = changed.replace(CHECK, f"{CHECK}'")
    file = tmp_path / "release.yml"
    file.write_text(changed, encoding="utf-8")
    assert pipeline.unguarded(file) == [PUBLISH]


def test_a_second_job_that_waits_for_nothing_is_noticed(tmp_path):
    file = tmp_path / "release.yml"
    extra = "\n  quick:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker push x\n"
    file.write_text(RELEASE.read_text(encoding="utf-8") + extra, encoding="utf-8")
    assert pipeline.unguarded(file) == ["docker push x"]


def test_all_images_are_checked_before_the_first_one_is_published():
    check = next(step["run"] for step in pipeline.steps(RELEASE) if pipeline.stops(step))
    assert check.startswith("python -m dockerlabs check --platform linux/amd64 linux/arm64 --")  # no names: all four
    published = next(step["run"] for step in pipeline.steps(RELEASE) if pipeline.publishes(step))
    assert f"for name in {' '.join(checks.IMAGES)}; do" in published


def test_only_the_publishing_job_may_write_to_the_registry():
    assert pipeline.may_publish(RELEASE) == ["publish"]
    assert pipeline.may_publish(WORKFLOWS / "ci.yml") == []


def test_ordinary_ci_checks_the_images_and_publishes_nothing():
    steps = pipeline.steps(WORKFLOWS / "ci.yml")
    assert any(map(pipeline.stops, steps))
    assert not any(map(pipeline.publishes, steps))


def test_actions_are_pinned_to_a_commit():
    for workflow in WORKFLOWS.glob("*.yml"):
        used = [step["uses"] for step in pipeline.steps(workflow) if "uses" in step]
        assert used
        assert all(re.search(r"@[0-9a-f]{40}$", name) for name in used)
