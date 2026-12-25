<a id="readme-top"></a>

<p align="right"><b>English</b> | <a href="README.pl.md">Polski</a></p>

<img src="docs/banner.png" alt="Banner with the title and bars showing how the image of one page shrinks from 350.9 MB to 21.5 MB" width="100%">

[![CI](https://img.shields.io/github/actions/workflow/status/kkkaxia/docker-labs/ci.yml?style=for-the-badge&label=tests&color=1e2648)](https://github.com/kkkaxia/docker-labs/actions/workflows/ci.yml)
![Docker](https://img.shields.io/badge/docker-29-1e2648?style=for-the-badge)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-1e2648?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/license-MIT-b5470f?style=for-the-badge)](LICENSE)

# Docker labs

Six labs with one question: how small, how quick to rebuild and how safe can a container image be? The images are changed step by step and measured:
size of the layers, rebuild time after one changed line, known vulnerabilities. Then the container is started and has to give the right answer.

The image of a static page went from 350.9 MB to 21.5 MB, a Go program fits in 5.9 MB, and none of the four final images has a package with a known
vulnerability that could already be fixed (Trivy, 25 December 2026).

[Labs](#labs) | [Sizes](#sizes-step-by-step) | [Mistakes found](#mistakes-found-while-rewriting) | [Run it](#run-it) | [Structure](#structure)

## Labs

<table>
<tr>
<td width="50%"><a href="labs/01_first_image/README.md"><img src="docs/cards/01_first_image.png" alt="Two bars: submitted image 351 MB, final image 22 MB" width="100%"></a><br><b><a href="labs/01_first_image/README.md">1. First image</a></b><br>One static page. Alpine instead of Ubuntu saves the most, 147.7 MB.</td>
<td width="50%"><a href="labs/02_multi_stage/README.md"><img src="docs/cards/02_multi_stage.png" alt="Two answers: 502 from the submitted image, 200 from the final one" width="100%"></a><br><b><a href="labs/02_multi_stage/README.md">2. Multi-stage build</a></b><br>The submitted image was the smallest, because Node was missing from it.</td>
</tr>
<tr>
<td><a href="labs/03_go_scratch/README.md"><img src="docs/cards/03_go_scratch.png" alt="A large square for the image with the compiler, 357 MB, and a small one for the program, 5.9 MB" width="100%"></a><br><b><a href="labs/03_go_scratch/README.md">3. Go in an empty image</a></b><br>No system, no shell, 5.9 MB. The program checks its own health.</td>
<td><a href="labs/04_python_service/README.md"><img src="docs/cards/04_python_service.png" alt="Two bars: the service on Debian has 178 MB, on Alpine 82 MB" width="100%"></a><br><b><a href="labs/04_python_service/README.md">4. Python service</a></b><br>Alpine instead of Debian saves 95.5 MB. A changed line is built in a fraction of a second. With the wrong order of layers pip downloads everything again, which takes from several to tens of seconds.</td>
</tr>
<tr>
<td><a href="labs/05_network/README.md"><img src="docs/cards/05_network.png" alt="Bars: three servers answer 100 requests each, two answer 150 each when one is stopped" width="100%"></a><br><b><a href="labs/05_network/README.md">5. Network</a></b><br>Three nginx servers behind a gateway. With one stopped, all 300 requests are still answered.</td>
<td><a href="labs/06_pipeline/README.md"><img src="docs/cards/06_pipeline.png" alt="Three bars with build times, the emulated build is the longest" width="100%"></a><br><b><a href="labs/06_pipeline/README.md">6. Pipeline</a></b><br>An image is built for two processors, started and scanned. Only then may it be published.</td>
</tr>
</table>

## Sizes, step by step

<img src="docs/sizes.gif" alt="Animation: the Go image shrinks from 357.2 MB to 5.9 MB, mostly through the second stage, the Python image from 184.6 MB to 80.4 MB, mostly through the smaller base image" width="100%">

A second stage and a smaller base image are often named together, but they do different things. For the Go program the second stage saves 339.6 MB,
because the compiler stays behind. For the Python service it saves 15.8 MB, and there the base image decides: Alpine instead of Debian takes away 95.5
MB.

A small image, a healthy container and a clean scan still do not say that the program works. Three submitted images show it:

| Submitted image | What looked good | What it did |
|---|---|---|
| Node program | the smallest of three variants, 69.8 MB | answered 502, the program was not in the image |
| Go program | health check: healthy | sent the compiled program as a web page, 8 MB |
| pipeline | passes the vulnerability scan | stopped at once with an import error |

That is why the check that comes before publishing starts every image and reads its answer.

## Mistakes found while rewriting

The submitted files are in the `submitted` folder of every lab, only the API key, an e-mail address and a home folder path were removed. The order of
the steps can be read in the submitted workflow. The other mistakes were repeated by running the files, the one with `git clone` on a small local
repository.

| Submitted work | Mistake | Effect | Now |
|---|---|---|---|
| lab 5, Node and nginx | Node stays in the first stage | every request gets 502 | two containers, tests run during the build |
| lab 6, Go | program copied as `index.html` of nginx | never started, reported as healthy | the program is the image and checks itself |
| lab 6, Go | source cloned in a `RUN` step | after a push the cache still gives the old version | the source is copied, Docker sees every change |
| assignment 1, Python | API key in a comment | published with the code | removed, the new weather service needs no key |
| assignment 1, Python | text from the form is not escaped | a `<script>` tag comes back as a tag | escaped, tested |
| assignment 2, GitHub Actions | `app.main:app` with `main.py` in another folder | the image stops with an error right after the start | started for both processors before publishing |
| assignment 2, GitHub Actions | Trivy runs after the image is pushed | a bad image is already in the registry | check first, publish only for a tag |
| lab 11, three nginx | pages saved as UTF-16 | a program that expects UTF-8 cannot find the text | UTF-8 and a named encoding |

## Run it

You need Docker with Compose. This starts all labs:

```bash
git clone https://github.com/kkkaxia/docker-labs.git
cd docker-labs
docker compose up --build --wait
```

Open http://localhost:8101 (page), 8102 (Node behind nginx), 8103 (Go), 8104 (weather) and 8105 (three servers, reload a few times). Stop everything
with `docker compose down -v`.

If Docker Hub answers `429 Too Many Requests`, build through a public mirror:

```bash
docker buildx create --name labs --buildkitd-config buildkitd.toml
BUILDX_BUILDER=labs docker compose up --build --wait
```

The measurements and tests are in Python:

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest                              # rules for Dockerfiles, saved numbers, workflows
pytest -m docker                    # builds and starts the images, 3 to 5 minutes
python -m dockerlabs check          # builds, starts and scans the four final images
python labs/03_go_scratch/run.py    # measures one lab again
```

## Structure

```text
compose.yaml          all labs at once
labs/01 ... 06        page, Dockerfile, program, run.py, figure, numbers
  steps/              variants between the first and the last image
  submitted/          the coursework, without the key, an e-mail address and a home folder path
  animation.py        draws the animation above, cards.py the small pictures
src/dockerlabs/
  size.py             layers of an exported image
  scan.py             Trivy without network and without the docker socket
  timing.py           rebuild after one changed line
  checks.py           start, answer, health, user
  rules.py            rules for Dockerfiles
  network.py, pipeline.py, charts.py
tests/                known answers: files of known size, a known forecast, counted requests
.github/workflows/    ci.yml checks, release.yml publishes to GHCR for a tag
```

## Limitations

- Measured on one computer: Apple silicon, Docker 29.9.3. Sizes for amd64 differ, and times depend on the machine.
- "Submitted" means the submitted Dockerfile on the base images of 24 December 2026, not the image that was built in 2025.
- Zero known vulnerabilities does not mean safer than Debian. Trivy lists vulnerabilities without a fix for Debian and Ubuntu, but [not for
  Alpine](https://github.com/aquasecurity/trivy/blob/v0.77.0/docs/guide/coverage/os/alpine.md), so after `apk upgrade` almost nothing is left to list.
- Trivy looks at packages. `node` and `python` themselves are plain files in the final images, not packages, and are not in its list.
- The numbers of vulnerabilities are valid for one day and one database (Trivy 0.77.0, 25 December 2026).
- Base images are pinned by digest, so someone has to update them. `apk upgrade` covers only the Alpine packages.
- Publishing to GHCR runs only on GitHub. Locally the part before it was checked, for both processors.
- The commands were run on macOS, `docker compose` only through the mirror so far. Nothing was tested on Windows.

## About

Coursework from Cloud Application Programming at Lublin University of Technology, spring 2025. The first versions are in the
[history](https://github.com/kkkaxia/docker-labs/commits/main), the code was rewritten in December 2026.

Contact: [mail@kkkaxia.com](mailto:mail@kkkaxia.com), [LinkedIn](https://www.linkedin.com/in/kateryna-zinchuk-951a0134a)

<p align="right">(<a href="#readme-top">back to top</a>)</p>
