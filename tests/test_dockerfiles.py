from pathlib import Path

import pytest

from dockerlabs import rules, settings

FINISHED = sorted(settings.LABS.glob("0*/Dockerfile"))
SUBMITTED = sorted(settings.LABS.glob("0*/submitted/Dockerfile"))


@pytest.mark.parametrize("dockerfile", FINISHED, ids=lambda p: p.parent.name)
def test_finished_dockerfiles_keep_the_rules(dockerfile):
    assert rules.broken(dockerfile) == []


@pytest.mark.parametrize("dockerfile", SUBMITTED, ids=lambda p: p.parents[1].name)
def test_the_rules_notice_the_submitted_dockerfiles(dockerfile):
    found = rules.broken(dockerfile)
    assert "runs as root" in found
    assert any(x.startswith("base image without") for x in found)


def test_there_are_five_finished_and_five_submitted_dockerfiles():
    assert (len(FINISHED), len(SUBMITTED)) == (5, 5)


def test_continued_lines_and_comments(tmp_path):
    file = tmp_path / "Dockerfile"
    file.write_text("# syntax\nFROM a:1 AS x\nRUN one \\\n    && two\nUSER 5\n")
    assert rules.instructions(file) == [("FROM", "a:1 AS x"), ("RUN", "one && two"), ("USER", "5")]


def test_packages_are_installed_before_the_program_is_copied():
    steps = [rest for _, rest in rules.instructions(Path(settings.LABS / "04_python_service" / "Dockerfile"))]
    assert next(i for i, x in enumerate(steps) if "pip install" in x) < steps.index("app.py .")
