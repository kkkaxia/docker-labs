# Lab 1: first image

One static page. The submitted image serves it with Apache on Ubuntu, the final one with nginx on Alpine Linux. The steps in between show where the
size goes.

![Sizes of five images with the same page, from 350.9 MB to 21.5 MB, with the number of known vulnerabilities](figure.png)

## What came out

| Image | Unpacked | Download | Known vulnerabilities | With a fix | Can stop a release |
|---|---:|---:|---:|---:|---:|
| submitted | 350.9 MB | 123.0 MB | 78 | 7 | 5 |
| tidy apt | 226.7 MB | 65.2 MB | 144 | 80 | 10 |
| Alpine | 79.0 MB | 21.3 MB | 12 | 12 | 3 |
| nginx | 19.8 MB | 8.9 MB | 19 | 19 | 9 |
| final | 21.5 MB | 9.7 MB | 0 | 0 | 0 |

"With a fix" counts the vulnerabilities for which a repaired package exists, "Can stop a release" those of them that are high or critical. Trivy lists
vulnerabilities without a fix for Debian and Ubuntu, but [not for
Alpine](https://github.com/aquasecurity/trivy/blob/v0.77.0/docs/guide/coverage/os/alpine.md). The totals of different systems cannot be compared, and
a zero on Alpine does not mean that nothing is wrong in the image.

What the steps change:

- **submitted:** the submitted Dockerfile, unchanged. Its `ubuntu:latest` is the image of 24 December 2026, Ubuntu 26.04, so this is not the image
  that was built in 2025.
- **tidy apt:** no `apt-get upgrade`, no recommended packages (`--no-install-recommends`), no package lists left in the layer.
- **Alpine:** the official Apache image on Alpine Linux. The system changes, and with it the build of Apache.
- **nginx:** the official nginx image, in its `alpine-slim` version. The server changes, and with it the packages that its authors put into the image.
- **final:** `apk upgrade`, a configuration for running without root, a health check.

- Apache on Alpine instead of Ubuntu takes away 147.7 MB, the most. The three changes to `apt` take away 124.2 MB and the nginx image 59.2 MB.
- Smaller is not always safer. The submitted image ran `apt-get upgrade`. Without it the image is smaller, but the number of known vulnerabilities
  grows from 78 to 144, and of those with a fix from 7 to 80, because the packages of the base image stay old.
- The final image is 1.7 MB larger than the one before it. That is `apk upgrade`, which replaces the packages with known vulnerabilities.
- After one changed line the page is rebuilt in 0.12 s, the submitted one in 0.12 s. The time covers the build without loading the image into Docker.
  In 7 runs the times lie between 0.11 s and 0.12 s, so there is no difference. The submitted file already copied the page after installing the
  packages, and the slow layer comes from the cache.

## Mistake in the first version

The Dockerfile says `EXPOSE 8080`, but Apache listens on 80. `EXPOSE` opens nothing, it is only a note for the reader, so Docker did not complain. A
request to port 8080 of the container gets no answer. The README of the time used port 80, which is why the page worked.

## Files

[`Dockerfile`](Dockerfile), [`nginx.conf`](nginx.conf), the steps in [`steps/`](steps) and the coursework in [`submitted/`](submitted). Measure again
with `python labs/01_first_image/run.py`.
