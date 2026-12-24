"""Build, start and scan the finished images. The exit code is 1 when any of them must not be published.

python -m dockerlabs check                                         # all four, for this computer
python -m dockerlabs check go --platform linux/amd64 linux/arm64
python -m dockerlabs check go --platform linux/amd64 --tag ghcr.io/kkkaxia/docker-labs/go:1.0.0
"""

from __future__ import annotations

import argparse
import sys

from dockerlabs import checks, docker, scan


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check"])
    parser.add_argument("names", nargs="*", help="images to check, all by default")
    parser.add_argument("--platform", nargs="+", default=[None], help="for example linux/amd64 linux/arm64")
    parser.add_argument("--tag", help="name the images TAG-amd64, TAG-arm64 instead of docker-labs/...")
    options = parser.parse_args()
    if unknown := set(options.names) - set(checks.IMAGES):
        parser.error(f"unknown image: {', '.join(unknown)}, choose from {', '.join(checks.IMAGES)}")

    failed = False
    print("Trivy", scan.update_database())
    with docker.builder():
        for name in options.names or checks.IMAGES:
            for platform in options.platform:
                suffix = f"-{platform.split('/')[-1]}" if platform else ""
                found = checks.check(name, platform, options.tag and options.tag + suffix)
                failed |= bool(found)
                print(f"{name:7} {platform or 'this computer':14} {'; '.join(found) or 'ok'}", flush=True)
    sys.exit(failed)


if __name__ == "__main__":
    main()
