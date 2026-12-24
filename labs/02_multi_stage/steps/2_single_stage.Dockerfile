# The whole node image with npm and yarn. It works, because the program is started this time.
FROM node:24.24.0-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f
WORKDIR /app
COPY package.json server.js ./
ARG VERSION=1.0.0
ENV VERSION=$VERSION
EXPOSE 8080
CMD ["node", "server.js"]
