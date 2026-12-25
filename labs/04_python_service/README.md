# Lab 4: Python service

A form with fifteen cities that shows the current weather, written with FastAPI.

![Sizes of five images of the weather service, from 184.6 MB to 80.4 MB, with the number of known vulnerabilities](figure.png)

## What came out

| Image | Unpacked | Download | Known vulnerabilities | With a fix | Can stop a release |
|---|---:|---:|---:|---:|---:|
| one stage | 184.6 MB | 60.2 MB | 239 | 6 | 0 |
| submitted | 168.8 MB | 50.1 MB | 239 | 6 | 0 |
| fewer packages | 177.9 MB | 53.7 MB | 236 | 3 | 1 |
| Alpine | 82.4 MB | 28.2 MB | 16 | 16 | 5 |
| final | 80.4 MB | 28.0 MB | 0 | 0 | 0 |

- The submitted image has two stages. The second one saves 15.8 MB: 7.0 MB is the download cache of pip and 8.1 MB is bytecode that Python writes
  while pip runs. `pip install --no-cache-dir` gives the first half without a second stage, so the final image has only one.
- "Fewer packages" is the new program: two direct dependencies instead of four, Python 3.14 instead of 3.12 and one stage. It is not smaller.
- Alpine instead of Debian saves 95.5 MB with the same Python packages.
- Debian reports 239 known vulnerabilities, 6 of them with a fix. None of the 6 is high or critical, so nothing stops a release. On Alpine there are
  16, all with a fix, and 5 of them stop a release until `apk upgrade` runs and pip is removed. This does not make the final image safer than the
  submitted one: Trivy lists vulnerabilities without a fix for Debian, but [not for
  Alpine](https://github.com/aquasecurity/trivy/blob/v0.77.0/docs/guide/coverage/os/alpine.md).
- Trivy looks at packages. `python` itself is compiled into `/usr/local` in the official images and is not in its list.
- The order of layers was right from the start: packages first, program last. A changed line costs 0.12 s (0.11 s to 0.12 s in 7 runs, without loading
  the image into Docker). If the program is copied before the packages are installed, the same change costs 5.66 s (5.17 s to 6.07 s), because pip
  downloads and installs everything again. This time depends on the internet connection: the same measurement on the evening before gave 21.43 s.

## Mistakes in the first version

- **An API key was published.** The first line of `main.py` was a comment with a key to OpenWeather. It is removed from the files here. A published
  key has to be revoked, deleting it from the file is not enough. The new version uses [Open-Meteo](https://open-meteo.com/), which needs no key.
- **The form returned what it was sent.** A country with the text `<script>alert(1)</script>` came back as a working tag. Now the text is escaped.
- **No time limit.** The request to the weather service had none, so a silent service would keep the visitor waiting. Now it is five seconds.

## Known answer

Real weather cannot be compared with anything. The test starts a small server that always forecasts -3.5 degrees and code 73, points the service at it
and expects "Krakow, Poland" with "-3.5 °C, snow".

## Files

[`Dockerfile`](Dockerfile), [`app.py`](app.py), [`requirements.txt`](requirements.txt) with fixed versions and checksums, the steps in
[`steps/`](steps) and the coursework in [`submitted/`](submitted). Measure again with `python labs/04_python_service/run.py`.
