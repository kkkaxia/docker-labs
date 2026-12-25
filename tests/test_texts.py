"""Every number in the README files and on the lab pages comes from results.json, together with the words around it."""

import re
from datetime import date

import pytest

from dockerlabs import report, settings

FOLDERS = sorted(settings.LABS.glob("0*"))
RESULTS = {folder.name: report.load(folder) for folder in FOLDERS}
PAGE, NODE, GO, PYTHON, NETWORK, PIPELINE = RESULTS.values()
MEASURED = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)? (?:MB|s\b|known vuln)")
WORDS = {1: "one", 2: "twice", 5: "five times", 6: "six times", 7: "seven times", 8: "eight times", 9: "nine times"}


def plain(text: str) -> str:
    """The text on one line, so that a sentence is found wherever it is wrapped."""
    return re.sub(r"\s+", " ", text)


def size(lab: dict, name: str) -> str:
    return f"{lab['variants'][name]['unpacked_mb']} MB"


def saved(lab: dict, before: str, after: str) -> str:
    return f"{abs(lab['variants'][before]['unpacked_mb'] - lab['variants'][after]['unpacked_mb']):.1f} MB"


def issues(lab: dict, name: str) -> int:
    return lab["variants"][name]["vulnerabilities"]


def spread(found: dict) -> str:
    return f"{found['min_s']:.2f} s to {found['max_s']:.2f} s"


def median(found: dict) -> str:
    return f"{found['median_s']:.2f} s"


def database() -> date:
    return date.fromisoformat(PAGE["measured"]["database"].split()[0])


def first_image() -> list[str]:
    old, new = (PAGE["variants"][name]["rebuild"] for name in ("submitted", "final"))
    shortest, longest = min(old["min_s"], new["min_s"]), max(old["max_s"], new["max_s"])
    return [
        f"from {size(PAGE, 'submitted')} to {size(PAGE, 'final')}, with the number",
        f"Apache on Alpine instead of Ubuntu takes away {saved(PAGE, 'tidy apt', 'Alpine')}, the most.",
        f"The three changes to `apt` take away {saved(PAGE, 'submitted', 'tidy apt')}",
        f"and the nginx image {saved(PAGE, 'Alpine', 'nginx')}.",
        f"grows from {issues(PAGE, 'submitted')} to {issues(PAGE, 'tidy apt')}, and of those with a fix from "
        f"{PAGE['variants']['submitted']['with_a_fix']} to {PAGE['variants']['tidy apt']['with_a_fix']}, because",
        f"The final image is {saved(PAGE, 'nginx', 'final')} larger than the one before it.",
        f"the page is rebuilt in {median(new)}, the submitted one in {median(old)}.",
        f"In {new['runs']} runs the times lie between {shortest:.2f} s and {longest:.2f} s",
    ]


def multi_stage() -> list[str]:
    final = NODE["variants"]["final"]["rebuild"]
    answers = [found["status"] for found in NODE["answers"].values()]
    assert answers[1] == answers[2]
    return [
        f"the submitted one answers {answers[0]}, the other two {answers[1]}",
        f"where nothing listens, and answers {answers[0]}.",
        f"the second stage saves {saved(NODE, 'one stage', 'final')}, mostly npm",
        f"Node itself is one file of {NODE['node_file_mb']} MB",
        f"{NODE['vulnerabilities_inside_npm']} of the {issues(NODE, 'one stage')} known vulnerabilities are in packages",
        f"is rebuilt in {median(final)} after one changed line ({spread(final)} in {final['runs']} runs)",
    ]


def go_scratch() -> list[str]:
    final, slow = GO["variants"]["final"]["rebuild"], GO["rebuild_without_cache_mount"]
    clone = GO["clone_during_build"]
    assert clone["first build"] == clone["after a push"]
    return [
        f"from {size(GO, 'one stage')} with the compiler to {size(GO, 'final')} with the program alone",
        f"The second stage saves {saved(GO, 'one stage', 'Alpine')} here",
        f"the same trick saves {saved(PYTHON, 'one stage', 'submitted')}.",
        f"Leaving Alpine out saves another {saved(GO, 'Alpine', 'scratch')}.",
        f"saves {saved(GO, 'scratch', 'final')}. - An image without a shell",
        f"is rebuilt in {median(final)} ({spread(final)} in {final['runs']} runs",
        f"for compiled packages it takes {median(slow)} ({spread(slow)}).",
        f"a page of {GO['submitted_answer']['bytes']:,} bytes",
        f'still shows "{clone["after a push"]}". Only a build without the cache shows "{clone["after a push, without cache"]}".',
    ]


def python_service() -> list[str]:
    final, slow = PYTHON["variants"]["final"]["rebuild"], PYTHON["rebuild_with_code_copied_first"]
    left = PYTHON["left_in_the_first_stage"]
    debian, alpine = PYTHON["variants"]["submitted"], PYTHON["variants"]["Alpine"]
    assert debian["stops_the_gate"] == 0
    assert alpine["with_a_fix"] == alpine["vulnerabilities"]
    return [
        f"from {size(PYTHON, 'one stage')} to {size(PYTHON, 'final')}, with the number",
        f"The second one saves {saved(PYTHON, 'one stage', 'submitted')}: {left['pip_cache_mb']} MB is the download cache",
        f"and {left['bytecode_of_python_and_pip_mb']} MB is bytecode",
        f"Alpine instead of Debian saves {saved(PYTHON, 'fewer packages', 'Alpine')} with",
        f"Debian reports {debian['vulnerabilities']} known vulnerabilities, {debian['with_a_fix']} of them with a fix. None of the {debian['with_a_fix']} is",
        f"On Alpine there are {alpine['vulnerabilities']}, all with a fix, and {alpine['stops_the_gate']} of them stop",
        f"A changed line costs {median(final)} ({spread(final)} in {final['runs']} runs",
        f"the same change costs {median(slow)} ({spread(slow)}), because pip",
        "on the evening before gave 21.43 s.",  # results.json in commit 5959c7f
    ]


def servers() -> list[str]:
    image, new = NETWORK["submitted"]["image"], NETWORK["image"]
    assert (image["stops_the_gate"], new["vulnerabilities"]) == (0, 0)
    every, two = (found["web1"] for found in NETWORK["answers"].values())
    return [
        f"answered {NETWORK['requests']} requests: {every} each when all work, {two} each when one of three is stopped",
        f"have {NETWORK['log_lines']['web1']} lines each",
        f"{image['unpacked_mb']} MB and {image['vulnerabilities']} known vulnerabilities, none of which stops a release.",
        f"The image used now has {new['unpacked_mb']} MB and none in its list",
        f"has {NETWORK['submitted']['bytes']} bytes, the same text in UTF-8 has {NETWORK['submitted']['bytes_in_utf8']}.",
        *(f"| {title} | {' | '.join(map(str, found.values()))} |" for title, found in NETWORK["answers"].items()),
    ]


def pipeline() -> list[str]:
    native, cross, emulated = PIPELINE["builds"].values()
    image = PIPELINE["submitted_image"]
    assert image["stops_the_gate"] == 0
    titles = ("for this processor (arm64)", "for amd64, cross-compiled", "for amd64, emulated")
    times = WORDS[round(emulated["median_s"] / native["median_s"])]
    return [
        f"{native['median_s']:.1f} s for this processor, {cross['median_s']:.1f} s cross-compiled for the other one, "
        f"{emulated['median_s']:.1f} s emulated",
        *(
            f"| {title} | {median(x)} | {x['min_s']:.2f} s | {x['max_s']:.2f} s |"
            for title, x in zip(titles, (native, cross, emulated), strict=True)
        ),
        f"the same build takes about {times} as long",
        f"of the {image['vulnerabilities']} known vulnerabilities in it, {image['high_or_critical']} are high or critical",
        f"`{image['last_line']}`",
    ]


PAGES = dict(zip(FOLDERS, (first_image, multi_stage, go_scratch, python_service, servers, pipeline), strict=True))


def table(lab: dict) -> list[str]:
    columns = ("vulnerabilities", "with_a_fix", "stops_the_gate")
    rows = []
    for name, row in lab.get("variants", {}).items():
        cells = [name, f"{row['unpacked_mb']} MB", f"{row['download_mb']} MB", *(row[x] for x in columns)]
        rows.append(f"| {' | '.join(map(str, cells))} |")
    return rows


def english() -> list[str]:
    old, new = (NODE["answers"][name]["status"] for name in ("submitted", "final"))
    every, two = (found["web1"] for found in NETWORK["answers"].values())
    return [
        f"The image of a static page went from {size(PAGE, 'submitted')} to {size(PAGE, 'final')}, a Go program fits in "
        f"{size(GO, 'final')}, and none of the four final images has a package with a known vulnerability that could already "
        f"be fixed (Trivy, {database().day} {database():%B %Y}).",
        f"the image of one page shrinks from {size(PAGE, 'submitted')} to {size(PAGE, 'final')}",
        f"submitted image {rounded(PAGE, 'submitted')}, final image {rounded(PAGE, 'final')}",
        f"Alpine instead of Ubuntu saves the most, {saved(PAGE, 'tidy apt', 'Alpine')}.",
        f"{old} from the submitted image, {new} from the final one",
        f"with the compiler, {rounded(GO, 'one stage')}, and a small one for the program, {size(GO, 'final')}",
        f"No system, no shell, {size(GO, 'final')}.",
        f"on Debian has {rounded(PYTHON, 'fewer packages')}, on Alpine {rounded(PYTHON, 'Alpine')}",
        f"Alpine instead of Debian saves {saved(PYTHON, 'fewer packages', 'Alpine')}.",
        f"three servers answer {every} requests each, two answer {two} each when one is stopped",
        f"all {NETWORK['requests']} requests are still answered",
        f"the Go image shrinks from {size(GO, 'one stage')} to {size(GO, 'final')}",
        f"the Python image from {size(PYTHON, 'one stage')} to {size(PYTHON, 'final')}",
        f"For the Go program the second stage saves {saved(GO, 'one stage', 'Alpine')}, because",
        f"For the Python service it saves {saved(PYTHON, 'one stage', 'submitted')}, and there",
        f"Alpine instead of Debian takes away {saved(PYTHON, 'fewer packages', 'Alpine')}.",
        f"the smallest of three variants, {size(NODE, 'submitted')} | answered {old}, the program",
        f"as a web page, {GO['submitted_answer']['bytes'] / 1e6:.0f} MB",
        f"every request gets {old} |",
        f"Docker {PAGE['measured']['docker']}.",
        f"(Trivy {PAGE['measured']['trivy']}, {database().day} {database():%B %Y})",
    ]


def polish() -> list[str]:
    old, new = (NODE["answers"][name]["status"] for name in ("submitted", "final"))
    every, two = (found["web1"] for found in NETWORK["answers"].values())
    day = f"{database().day} grudnia {database().year}"
    texts = [
        f"Obraz strony statycznej zmalał z {size(PAGE, 'submitted')} do {size(PAGE, 'final')}, program w Go mieści się w "
        f"{size(GO, 'final')}, a w żadnym z czterech końcowych obrazów nie ma pakietu ze znaną podatnością, którą można już "
        f"naprawić (Trivy, {day}).",
        f"obraz jednej strony maleje z {size(PAGE, 'submitted')} do {size(PAGE, 'final')}",
        f"obraz oddany {rounded(PAGE, 'submitted')}, obraz końcowy {rounded(PAGE, 'final')}",
        f"Najwięcej, {saved(PAGE, 'tidy apt', 'Alpine')}, daje Alpine zamiast Ubuntu.",
        f"{old} z oddanego obrazu i {new} z końcowego",
        f"obraz z kompilatorem, {rounded(GO, 'one stage')}, a mały to sam program, {size(GO, 'final')}",
        f"bez powłoki, {size(GO, 'final')}.",
        f"na Debianie zajmuje {rounded(PYTHON, 'fewer packages')}, na Alpine {rounded(PYTHON, 'Alpine')}",
        f"Alpine zamiast Debiana oszczędza {saved(PYTHON, 'fewer packages', 'Alpine')}.",
        f"odpowiadają po {every} razy, a gdy jeden stoi, dwa pozostałe po {two} razy",
        f"na wszystkie {NETWORK['requests']} żądań",
        f"maleje z {size(GO, 'one stage')} do {size(GO, 'final')}",
        f"ze {size(PYTHON, 'one stage')} do {size(PYTHON, 'final')}",
        f"W programie w Go drugi etap oszczędza {saved(GO, 'one stage', 'Alpine')}, bo",
        f"W usłudze w Pythonie oszczędza {saved(PYTHON, 'one stage', 'submitted')} i tam",
        f"Alpine zamiast Debiana zabiera {saved(PYTHON, 'fewer packages', 'Alpine')}.",
        f"najmniejszy z trzech wariantów, {size(NODE, 'submitted')} | odpowiadał {old}, bo",
        f"jako stronę, {GO['submitted_answer']['bytes'] / 1e6:.0f} MB",
        f"każde żądanie dostaje {old} |",
    ]
    texts = [re.sub(r"(\d)\.(\d+ MB)", r"\1,\2", text) for text in texts]
    return [*texts, f"Dockerem {PAGE['measured']['docker']}.", f"(Trivy {PAGE['measured']['trivy']}, {day})"]


def rounded(lab: dict, name: str) -> str:
    return f"{lab['variants'][name]['unpacked_mb']:.0f} MB"


def expected(name: str) -> list[str]:
    """Sentences that have to stand in this file, built from the saved numbers."""
    if name.startswith("README"):
        return english() if name == "README.md" else polish()
    folder = settings.ROOT / name
    return [*PAGES[folder.parent](), *table(RESULTS[folder.parent.name])]


FILES = ["README.md", "README.pl.md", *(f"labs/{folder.name}/README.md" for folder in FOLDERS)]


def problems(name: str, text: str) -> list[str]:
    """Expected sentences that are missing, and measured numbers that belong to none of them."""
    text = plain(text)
    missing = [f"missing: {x}" for x in expected(name) if x not in text]
    for sentence in sorted(expected(name), key=len, reverse=True):
        text = text.replace(sentence, " ")
    return missing + [f"not from results.json: {x}" for x in MEASURED.findall(text)]


@pytest.mark.parametrize("name", FILES)
def test_the_numbers_in_a_text_are_the_saved_numbers(name):
    assert problems(name, (settings.ROOT / name).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("name", FILES)
def test_a_changed_number_is_noticed(name):
    """Every number of an expected sentence is raised by one in its last digit, one at a time."""
    text = plain((settings.ROOT / name).read_text(encoding="utf-8"))
    places = set()
    for sentence in expected(name):
        start = text.index(sentence)
        places |= {start + match.end() - 1 for match in re.finditer(r"\d+(?:[.,]\d+)*", sentence)}
    assert places
    for last in places:
        changed = text[:last] + str((int(text[last]) + 1) % 10) + text[last + 1 :]
        assert problems(name, changed), f"nobody noticed a change in: {text[last - 30 : last + 20]}"


def test_the_final_images_have_no_known_vulnerabilities():
    assert [lab["variants"]["final"]["vulnerabilities"] for lab in (PAGE, NODE, GO, PYTHON)] == [0, 0, 0, 0]


def test_alpine_lists_only_vulnerabilities_with_a_fix():
    """Why a zero on Alpine is not compared with a number from Debian."""
    rows = [row for lab in (PAGE, GO, PYTHON) for row in lab["variants"].values()]
    alpine = [row for row in rows if row["system"].startswith("alpine")]
    assert sum(row["vulnerabilities"] for row in alpine) > 0
    assert all(row["with_a_fix"] == row["vulnerabilities"] for row in alpine)


def test_all_labs_used_the_same_database():
    assert len({lab["measured"]["database"] for lab in RESULTS.values()}) == 1
