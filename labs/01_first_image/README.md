# Lab 1: first image

One static page. The submitted image serves it with Apache on Ubuntu, the final one with nginx on Alpine Linux. Every step in between changes one
thing, so its effect can be read on its own.

![Sizes of five images with the same page, from 350.9 MB to 21.5 MB, with the number of known vulnerabilities](figure.png)

## What came out

| Image | Unpacked | Download | Known vulnerabilities | Can stop a release |
|---|---:|---:|---:|---:|
| submitted | 350.9 MB | 123.0 MB | 76 | 5 |
| tidy apt | 226.7 MB | 65.2 MB | 142 | 10 |
| Alpine | 79.0 MB | 21.3 MB | 12 | 3 |
| nginx | 19.8 MB | 8.9 MB | 19 | 9 |
| final | 21.5 MB | 9.7 MB | 0 | 0 |

"Can stop a release" counts high and critical vulnerabilities for which a fixed package already exists.

- Alpine instead of Ubuntu, with the same server, takes away 147.7 MB. A tidier `apt` command takes away 124.2 MB and nginx instead of Apache 59.2 MB.
- Smaller is not always safer. The submitted image ran `apt-get upgrade`. Without it the image is smaller, but the number of known vulnerabilities
  grows from 76 to 142, because the packages of the base image stay old.
- The final image is 1.7 MB larger than the one before it. That is `apk upgrade`, which replaces the packages with known vulnerabilities.
- After one changed line the page is rebuilt in 0.12 s, the submitted one in 0.11 s. In 7 runs the times lie between 0.11 s and 0.16 s, so the
  difference is within noise. The submitted file already copied the page after installing the packages, and the slow layer comes from the cache.

## Mistake in the first version

The Dockerfile says `EXPOSE 8080`, but Apache listens on 80. `EXPOSE` opens nothing, it is only a note for the reader, so Docker did not complain. A
request to port 8080 of the container gets no answer. The README of the time used port 80, which is why the page worked.

## Files

[`Dockerfile`](Dockerfile), [`nginx.conf`](nginx.conf), the steps in [`steps/`](steps) and the coursework in [`submitted/`](submitted). Measure again with
`python labs/01_first_image/run.py`.
