# Lab 3: a Go program in an empty image

Go compiles to one file that needs no libraries, so the final image starts from `scratch`: no shell, no package manager, only the program.

![Sizes of five images, from 357.2 MB with the compiler to 5.9 MB with the program alone](figure.png)

## What came out

| Image | Unpacked | Download | Known vulnerabilities | With a fix | Can stop a release |
|---|---:|---:|---:|---:|---:|
| submitted | 77.8 MB | 33.5 MB | 19 | 19 | 9 |
| one stage | 357.2 MB | 98.2 MB | 12 | 12 | 3 |
| Alpine | 17.6 MB | 9.1 MB | 12 | 12 | 3 |
| scratch | 8.7 MB | 4.9 MB | 0 | 0 | 0 |
| final | 5.9 MB | 2.5 MB | 0 | 0 | 0 |

- The second stage saves 339.6 MB here, because the Go compiler stays behind. In [lab 4](../04_python_service/README.md) the same trick saves 15.8 MB.
- Leaving Alpine out saves another 8.9 MB. Building without the symbol table and without local paths (`-trimpath -ldflags "-s -w"`) saves 2.8 MB.
- An image without a shell has no `curl` for a health check, so the program checks itself: `/hello -health` asks the running server for its page and
  looks for the heading in it.
- After one changed line the final image is rebuilt in 0.36 s (0.34 s to 0.37 s in 7 runs, without loading the image into Docker). Without the cache
  mount for compiled packages it takes 2.94 s (2.89 s to 2.96 s). A new CI runner starts with an empty cache and does not get this gain.

## Two mistakes in the first version

**The program was never started.** The last stage copied the compiled program into the web folder of nginx, under the name `index.html`. A visitor
gets a page of 8,015,347 bytes that starts with `ELF`, the mark of a Linux program. The health check ran `curl -f` and saw status 200, so docker
reported the container as healthy. A health check has to read the answer: a test puts an `ELF` file in place of the page and expects "unhealthy" from
the new nginx images.

**The build could contain old code.** The first stage ran `git clone`. Docker compares the text of the command, not the content of the repository, so
after a push the clone comes from the cache. In the experiment the second version is pushed, the image is built again and still shows "version one".
Only a build without the cache shows "version two". The Dockerfile now copies `main.go` from its own folder, and Docker notices every change in it.

The original clone needed a private SSH key, so it is not repeated here. [Step 1](steps/1_submitted_without_ssh.Dockerfile) copies `main.go` instead,
the rest is as submitted. The experiment with `git clone` uses a small repository served from the same computer.

## Files

[`Dockerfile`](Dockerfile), [`main.go`](main.go), the steps in [`steps/`](steps) and the coursework in [`submitted/`](submitted). Measure again with
`python labs/03_go_scratch/run.py`. The clone experiment needs Docker Desktop, because it uses the name `host.docker.internal`.
