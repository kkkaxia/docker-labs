import re

from dockerlabs import pipeline, settings

WORKFLOWS = settings.ROOT / ".github" / "workflows"
SUBMITTED = settings.LABS / "06_pipeline" / "submitted" / ".github" / "workflows" / "build.yml"


def test_the_submitted_workflow_scanned_an_image_that_was_already_public():
    assert pipeline.order(SUBMITTED) == ["publish", "check"]


def test_the_release_checks_first_and_runs_only_for_a_tag():
    assert pipeline.order(WORKFLOWS / "release.yml") == ["check", "publish"]
    assert pipeline.triggers(WORKFLOWS / "release.yml") == {"push": {"tags": ["v*"]}}


def test_ordinary_ci_publishes_nothing():
    assert pipeline.order(WORKFLOWS / "ci.yml") == ["check"]


def test_a_failed_check_cannot_be_skipped():
    for step in pipeline.steps(WORKFLOWS / "release.yml"):
        assert "continue-on-error" not in step
        assert "if" not in step


def test_actions_are_pinned_to_a_commit():
    for workflow in WORKFLOWS.glob("*.yml"):
        used = [step["uses"] for step in pipeline.steps(workflow) if "uses" in step]
        assert used
        assert all(re.search(r"@[0-9a-f]{40}$", name) for name in used)
