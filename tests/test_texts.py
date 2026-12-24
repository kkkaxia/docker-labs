"""Numbers in the README files and on the lab pages have to come from results.json."""

import re

import pytest

from dockerlabs import report, settings

FOLDERS = sorted(settings.LABS.glob("0*"))
RESULTS = {folder.name: report.load(folder) for folder in FOLDERS}
READMES = {"README.md": ".", "README.pl.md": ","}  # decimal separator
MEASURED = re.compile(r"(?<![\w.,])(\d+(?:\.\d+)?) (MB|s)\b")


def numbers(value) -> list[float]:
    """All measured numbers, without the description of the computer."""
    if isinstance(value, dict):
        value = [item for key, item in value.items() if key != "measured"]
    if isinstance(value, list):
        return [n for item in value for n in numbers(item)]
    return [value] if isinstance(value, int | float) and not isinstance(value, bool) else []


def savings(results: dict) -> list[float]:
    """Differences between the sizes of two variants, which the texts quote as well."""
    sizes = [row["unpacked_mb"] for row in results.get("variants", {}).values()]
    return [round(abs(a - b), 1) for a in sizes for b in sizes]


def unknown(text: str, known: list[float]) -> list[str]:
    """Sizes and times in the text that are not among the known numbers, compared with the precision of the text."""
    missing = []
    for number, unit in MEASURED.findall(text):
        digits = len(number.partition(".")[2])
        if not any(abs(round(value, digits) - float(number)) < 1e-9 for value in known):
            missing.append(f"{number} {unit}")
    return missing


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_sizes_and_times_on_a_lab_page_were_measured(folder):
    found = RESULTS[folder.name]
    known = numbers(found) + savings(found) + savings(RESULTS["04_python_service"])
    known.append(RESULTS["03_go_scratch"]["rebuild_without_cache_mount"]["median_s"])  # lab 6 compares itself with it
    text = (folder / "README.md").read_text(encoding="utf-8")
    assert unknown(text, known) == []


@pytest.mark.parametrize("folder", [f for f in FOLDERS if "variants" in RESULTS[f.name]], ids=lambda p: p.name)
def test_the_table_on_a_lab_page_is_the_saved_table(folder):
    text = (folder / "README.md").read_text(encoding="utf-8")
    for name, row in RESULTS[folder.name]["variants"].items():
        cells = [name, f"{row['unpacked_mb']} MB", f"{row['download_mb']} MB", row["vulnerabilities"]]
        assert f"| {' | '.join(map(str, [*cells, row['stops_the_gate']]))} |" in text


@pytest.mark.parametrize(("name", "point"), READMES.items())
def test_sizes_and_times_in_the_readme_were_measured(name, point):
    text = (settings.ROOT / name).read_text(encoding="utf-8")
    if point == ",":
        text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    known = [8.0]  # the Go program sent as a page, rounded; the exact size is checked below
    for found in RESULTS.values():
        known += numbers(found) + savings(found)
    assert unknown(text, known) == []


def sentences(point: str) -> list[str]:
    """Numbers together with the words around them, as they stand in both README files."""
    page, go, python = (RESULTS[x]["variants"] for x in ("01_first_image", "03_go_scratch", "04_python_service"))
    slow = RESULTS["04_python_service"]["rebuild_with_code_copied_first"]["median_s"]
    texts = [
        f"{page['submitted']['unpacked_mb']} MB",
        f"{page['final']['unpacked_mb']} MB",
        f"{page['tidy apt']['unpacked_mb'] - page['Alpine']['unpacked_mb']:.1f} MB",
        f"{go['one stage']['unpacked_mb'] - go['Alpine']['unpacked_mb']:.1f} MB",
        f"{go['final']['unpacked_mb']} MB",
        f"{python['one stage']['unpacked_mb'] - python['submitted']['unpacked_mb']:.1f} MB",
        f"{python['fewer packages']['unpacked_mb'] - python['Alpine']['unpacked_mb']:.1f} MB",
        f"{python['final']['rebuild']['median_s']} s",
        f"{slow} s",
        f"{RESULTS['02_multi_stage']['variants']['submitted']['unpacked_mb']} MB",
    ]
    return [text.replace(".", point) for text in texts]


@pytest.mark.parametrize(("name", "point"), READMES.items())
def test_the_readme_quotes_the_main_numbers(name, point):
    text = (settings.ROOT / name).read_text(encoding="utf-8")
    assert [x for x in sentences(point) if x not in text] == []
    count = RESULTS["04_python_service"]["variants"]["submitted"]["vulnerabilities"]
    assert {"README.md": f"From {count} known", "README.pl.md": f"Z {count} znanych"}[name] in text
    assert RESULTS["01_first_image"]["measured"]["trivy"] in text
    assert RESULTS["01_first_image"]["measured"]["docker"] in text


def test_the_final_images_have_no_known_vulnerabilities_as_the_readme_says():
    finals = [found["variants"]["final"]["vulnerabilities"] for found in RESULTS.values() if "variants" in found]
    assert finals == [0, 0, 0, 0]


def test_counts_named_on_the_lab_pages():
    pages = {f.name: (f / "README.md").read_text(encoding="utf-8").replace("\n", " ") for f in FOLDERS}
    node, go, net = (RESULTS[x] for x in ("02_multi_stage", "03_go_scratch", "05_network"))
    whole = node["variants"]["one stage"]["vulnerabilities"]
    assert f"{node['vulnerabilities_inside_npm']} of the {whole} known" in pages["02_multi_stage"]
    assert f"a page of {go['submitted_answer']['bytes']:,} bytes" in pages["03_go_scratch"]
    assert round(go["submitted_answer"]["bytes"] / 1e6) == 8
    assert f"{net['submitted']['image']['vulnerabilities']} known" in pages["05_network"]
    assert f"{net['submitted']['bytes']} bytes" in pages["05_network"]
    assert f"UTF-8 has {net['submitted']['bytes_in_utf8']}" in pages["05_network"]
    for title, found in net["answers"].items():
        assert f"| {title} | {' | '.join(map(str, found.values()))} |" in pages["05_network"]


def test_the_check_notices_a_changed_number():
    assert unknown("The image has 21.6 MB and is built in 0.2 s.", [21.5, 0.2]) == ["21.6 MB"]
