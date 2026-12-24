# The submitted Dockerfile with one change: main.go is copied from this folder. The original first stage cloned a
# repository over SSH and needed a private key. Only main.go leaves that stage, so the final image is the same.
FROM golang:alpine AS builder

WORKDIR /app
COPY main.go .

RUN go mod init myapp
ARG VERSION=0.1.0
ENV CGO_ENABLED=0
RUN go build -o app -ldflags "-X main.version=$VERSION"

FROM nginx:alpine

COPY --from=builder /app/app /usr/share/nginx/html/index.html

HEALTHCHECK --interval=30s --timeout=3s CMD curl -f http://localhost || exit 1
