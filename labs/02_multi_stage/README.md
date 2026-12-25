# Lab 2: multi-stage build

A small Node program says which container answered. The first stage has everything needed to build, the second one only what is needed to run.

![Sizes and answers of three images: the submitted one answers 502, the other two 200](figure.png)

## What came out

| Image | Unpacked | Download | Known vulnerabilities | With a fix | Can stop a release | Answer |
|---|---:|---:|---:|---:|---:|---:|
| submitted | 69.8 MB | 29.0 MB | 19 | 19 | 9 | 502 |
| one stage | 169.7 MB | 62.4 MB | 41 | 40 | 25 | 200 |
| final | 141.9 MB | 54.6 MB | 0 | 0 | 0 | 200 |

- The submitted image is the smallest because it does not contain Node. The second stage starts from nginx and copies `index.js` into the folder with
  web pages. nginx passes every request to port 8080, where nothing listens, and answers 502.
- Its health check did notice: Docker reports the container as unhealthy. The new one asks for the page and looks for the version in it, so an error
  in the program makes the container unhealthy too.
- In the working image the second stage saves 27.8 MB, mostly npm and yarn. Node itself is one file of 128.5 MB, so the image cannot get much smaller
  while the program needs Node.
- Trivy looks at packages. `node` itself is a copied file and is not in its list, so the zero says nothing about Node.
- Leaving npm out matters more for the scan: 29 of the 41 known vulnerabilities are in packages that npm brings along.
- The final image is rebuilt in 0.44 s after one changed line (0.42 s to 0.44 s in 7 runs) without loading the image into Docker, and runs its tests
  during that time.

nginx and Node now run in two containers, described in [`compose.yaml`](compose.yaml). The tests of the program run in the first stage, so an image
with a failing test is never built.

## Files

[`Dockerfile`](Dockerfile), [`server.js`](server.js), [`server.test.js`](server.test.js), [`proxy.conf`](proxy.conf) and the coursework in
[`submitted/`](submitted). Measure again with `python labs/02_multi_stage/run.py`.
