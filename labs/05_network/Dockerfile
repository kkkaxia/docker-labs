FROM nginx:1.30.9-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682 AS base
# A new named volume copies the owner of this folder, so nginx can write its log without root.
RUN apk upgrade --no-cache && install -d -o 101 -g 101 /logs && rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/nginx.conf
USER 101:101
EXPOSE 8080
# /healthz gives a real page: the one from the disk in a web server, the one from a server behind it in the gateway.
ENV HEALTH_TEXT="Answer from"
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --start-interval=1s \
    CMD wget -q -O - http://127.0.0.1:8080/healthz | grep -q "$HEALTH_TEXT"

FROM base AS web
COPY web.conf /etc/nginx/conf.d/

FROM base AS gateway
COPY gateway.conf /etc/nginx/conf.d/
