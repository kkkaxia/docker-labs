# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [SemVer](https://semver.org/).

## [1.0.0] - 2026-12-25

### Changed

- Six separate repositories became one, with a page, a script and saved numbers for every lab. The submitted files stay in `submitted` folders as the
  starting point of the measurements.
- Finished images start from versions pinned by digest, run without root and on a read-only disk, and have a health check that
  reads the page instead of trusting status 200.
- Lab 3 starts from `scratch`: 5.9 MB, the submitted image had 77.8 MB.
- Lab 4 uses Open-Meteo instead of OpenWeather, so it needs no API key.
- Lab 5 has one public port instead of three, and the web servers cannot reach the internet.

### Fixed

- Lab 1: the Dockerfile declared port 8080 while the server listened on 80.
- Lab 2: the final image had no Node and answered 502 to every request.
- Lab 3: nginx sent the compiled program as a web page of 8,015,347 bytes and the health check called it healthy.
- Lab 3: `git clone` in a `RUN` step was taken from the cache, so a build after a push contained the old code.
- Lab 4: text from the form was returned without escaping, and the request to the weather service had no time limit.
- Lab 5: pages were saved as UTF-16 without a declared encoding, 204 bytes instead of 101.
- Lab 6: the image could not start, because the command named a module that did not exist.
- Lab 6: the vulnerability scan ran after the image was already published.

### Security

- An API key was removed from a comment in the submitted Python files, also in the history of this repository.

### Added

- Measurements of layer sizes, rebuild time and known vulnerabilities for every step.
- An animation of two images that become smaller step by step, drawn from the saved numbers.
- Tests with known answers and a check that builds, starts and scans every image for two processors.
- Publishing to GHCR for a version tag, only when all four images have passed the check.
- README in English and Polish.

## [0.1.0] - 2025-06-02

- Coursework from spring 2025.
