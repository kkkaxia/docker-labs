# Lab 6: from a commit to a published image

GitHub Actions builds the image for two kinds of processors, checks it and publishes it to the GitHub container registry.

![Build times of the Go image: 3.2 s for this processor, 3.2 s cross-compiled for the other one, 23.1 s emulated](figure.png)

## What came out

A Mac has an arm64 processor, most servers have amd64. The image for the other processor can be built in two ways. They are compared on the Go image,
without its cache mount and without loading the result into Docker.

| Rebuild after one changed line, 7 runs | median | shortest | longest |
|---|---:|---:|---:|
| for this processor (arm64) | 3.23 s | 3.17 s | 3.24 s |
| for amd64, cross-compiled | 3.19 s | 3.15 s | 3.30 s |
| for amd64, emulated | 23.10 s | 22.44 s | 23.57 s |

- The Go compiler can write a program for another processor. One word in the Dockerfile, `--platform=$BUILDPLATFORM`, keeps the compiler on the native
  one. The difference to a native build is within noise.
- When the compiler itself is emulated, the same build takes about seven times as long.
- All four images start, answer and pass the scan on both processors. The foreign one is emulated.

## Two mistakes in the first version

**The scan ran too late.** The workflow pushed the image to the registry and scanned it in the next step. The README of the time said the scan blocks
bad images, but a failed scan only marked the run as red, while the image was already in the registry.

**The image never started.** The Dockerfile copies `main.py` to `/app`, but the command asks for `app.main`. The container stops with
`ModuleNotFoundError: No module named 'app'`. The build passed. The scan passes too: of the 239 known vulnerabilities in it, 53 are high or critical,
but none of these has a fix, and the workflow ignored unfixed ones. No step started the container.

## How it works now

[`ci.yml`](../../.github/workflows/ci.yml) runs for every change and publishes nothing. [`release.yml`](../../.github/workflows/release.yml) runs only
for a version tag:

1. The job `check` builds the four images for both processors, starts each on a read-only disk without root, compares its answer and its health, and
   scans it. This job cannot write to the registry.
2. If one image fails, the job fails and none of the four is published.
3. The job `publish` needs `check`. It gets the images that were checked as a file and pushes them. They are not built again.

A test reads both workflows and looks for publishing steps that have no working check before them. It finds one in the submitted workflow and none in
the new one. It also has to notice attempts to get around the check, such as `|| true` or a job that does not wait for `check`.

Actions and the scanner are pinned to a commit or a digest. The submitted workflow used `trivy-action@master`, that is, whatever is there on the day
of the run. In March 2026 attackers [replaced 76 of the 77 version
tags](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) of that action with their own code.

Publishing itself runs only on GitHub and was not tried locally.

## Files

[`src/dockerlabs/checks.py`](../../src/dockerlabs/checks.py), [`src/dockerlabs/pipeline.py`](../../src/dockerlabs/pipeline.py) and the coursework in
[`submitted/`](submitted). Measure again with `python labs/06_pipeline/run.py`.
