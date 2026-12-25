FROM nginx:1.30.9-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682

# The base image is rebuilt less often than Alpine publishes fixes.
RUN apk upgrade --no-cache

COPY nginx.conf /etc/nginx/nginx.conf
COPY index.html /usr/share/nginx/html/

USER 101:101
EXPOSE 8080
# The heading has to be there: nginx answers 200 for any file that is called index.html.
HEALTHCHECK --interval=10s --timeout=2s CMD wget -q -O - http://127.0.0.1:8080/ | grep -q "<h1>Lab 1: first image</h1>"
