import pytest

from dockerlabs import settings, timing


def test_every_change_is_new():
    change = timing.appended("// {}")
    texts = {change("code", i) for i in range(5)}
    assert len(texts) == 5
    assert all(x.startswith("code\n// change ") for x in texts)


def test_a_replaced_text_reaches_the_program():
    assert timing.replaced("Hello")('print("Hello")', 3) != 'print("Hello")'


def test_the_summary_gives_the_middle_and_the_spread():
    assert timing.summary([3.0, 1.0, 9.0]) == {"median_s": 3.0, "min_s": 1.0, "max_s": 9.0, "runs": 3}


def test_the_cache_mount_is_found():
    dockerfile = (settings.LABS / "03_go_scratch" / "Dockerfile").read_text()
    changed = timing.without_cache_mounts(dockerfile)
    assert "--mount" not in changed
    assert "go build" in changed
    with pytest.raises(AssertionError):
        timing.without_cache_mounts(changed)
