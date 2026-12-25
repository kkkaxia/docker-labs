from dockerlabs import checks, scan


def issue(severity: str, fixed: str | None = None) -> dict:
    found = {"PkgName": "zlib", "InstalledVersion": "1.0", "VulnerabilityID": f"CVE-{severity}", "Severity": severity}
    return found | ({"FixedVersion": fixed} if fixed else {})


REPORT = {
    "Metadata": {"OS": {"Family": "alpine", "Name": "3.25"}},
    "Results": [
        {"Packages": [{}, {}, {}], "Vulnerabilities": [issue("CRITICAL"), issue("HIGH", "1.1"), issue("LOW", "1.1")]},
        {"Packages": [{}]},
    ],
}


def test_only_serious_vulnerabilities_with_a_fix_stop_the_gate():
    assert scan.blocking(REPORT) == ["zlib 1.0: CVE-HIGH"]
    assert scan.count(REPORT) == {
        "system": "alpine 3.25",
        "packages": 4,
        "vulnerabilities": 3,
        "with_a_fix": 2,
        "high_or_critical": 2,
        "stops_the_gate": 1,
    }


def test_vulnerabilities_are_found_by_folder():
    npm = {**issue("LOW"), "PkgPath": "usr/lib/npm/tar/package.json"}
    assert scan.inside({"Results": [{"Vulnerabilities": [npm, issue("LOW")]}]}, "usr/lib/npm/") == 1


def test_an_image_without_a_system_is_counted_too():
    assert scan.count({"Results": None})["system"] == "none"


def test_problems_are_named():
    good = {"status": 200, "expected_text": True, "health": "healthy", "user": "101:101"}
    assert checks.problems(good) == []
    bad = {"status": 502, "expected_text": False, "health": "unhealthy", "user": "root"}
    assert len(checks.problems(bad)) == 4
