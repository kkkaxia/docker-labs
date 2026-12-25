# Stage 1: everything needed to check the program. Nothing except node and server.js leaves this stage.
FROM node:24.24.0-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS build
WORKDIR /app
COPY package.json server.js server.test.js ./
RUN npm test && touch /tested

# Stage 2: the same Alpine release that the node image is built on, without npm and yarn.
FROM alpine:3.25.1@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
RUN apk upgrade --no-cache && apk add --no-cache libstdc++ && adduser -D -H -u 10001 app
COPY --from=build /usr/local/bin/node /usr/local/bin/node
COPY --from=build /app/server.js /app/server.js

ARG VERSION=1.0.0
ENV VERSION=$VERSION

USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=2s \
    CMD wget -q -O - http://127.0.0.1:8080/ | grep -q "^Version: $VERSION$"
CMD ["node", "/app/server.js"]
