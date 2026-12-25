# Lab 5: three web servers behind a gateway

Three nginx containers with their own pages and logs. The coursework published each of them on its own port. Now there is one way in: a gateway, also
nginx, which passes the requests on in turn.

![Which server answered 300 requests: 100 each when all work, 150 each when one of three is stopped](figure.png)

## What came out

The number of requests is known, so the answers and the logs can be counted.

| 300 requests | web1 | web2 | web3 | failed |
|---|---:|---:|---:|---:|
| all servers | 100 | 100 | 100 | 0 |
| web2 stopped | 150 | 0 | 150 | 0 |

- The access logs in the three volumes have 100 lines each after the first round. Health checks are not logged, otherwise the numbers would not agree.
- When `web2` is stopped, the gateway waits up to a second for it, asks the next server and leaves `web2` out for a while. No visitor sees an error.
- The health check of the gateway asks for a page through one of the servers. When all three are stopped, it answers with an error and becomes
  unhealthy. After they come back, nginx remembers the failure for up to ten seconds, so for a moment the gateway can be healthy and still answer with
  an error.
- The web servers are in a network marked `internal`. `web1` can open the page of `web2`, but not a page on the internet, and it has no port on the
  computer. The gateway is in both networks.
- The submitted containers ran `nginx:latest` as root: 187.1 MB and 480 known vulnerabilities, none of which stops a release. The image used now has
  21.5 MB and none in its list, but for Alpine that list leaves out vulnerabilities without a fix. The jar files of `gettext` in `nginx:latest` were
  not scanned: Trivy needs a second database for them.

## Mistake in the first version

The pages were written with `echo ... > index.html` in PowerShell, which saves text as UTF-16. nginx sends the file as it is and names no encoding. A
browser recognises it by the first two bytes and shows it correctly, but a program that expects UTF-8 does not find the word "web1" in the answer. The
file has 204 bytes, the same text in UTF-8 has 101.

The commands also used absolute Windows paths, so they worked on one computer only. [`compose.yaml`](compose.yaml) uses paths relative to itself.

## Files

[`compose.yaml`](compose.yaml), [`Dockerfile`](Dockerfile), [`gateway.conf`](gateway.conf), [`web.conf`](web.conf) and the coursework in
[`submitted/`](submitted). Start only this lab with `docker compose -f labs/05_network/compose.yaml up --build --wait` and open http://localhost:8105,
or measure again with `python labs/05_network/run.py`. The measurement has its own containers and does not stop the ones started by hand.
