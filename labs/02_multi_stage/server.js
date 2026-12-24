const http = require("node:http");
const os = require("node:os");

const version = process.env.VERSION || "unknown";

const server = http.createServer((request, response) => {
  if (request.url === "/healthz") {
    response.end("ok\n");
    return;
  }
  const address = request.socket.localAddress.replace("::ffff:", "");
  response.setHeader("Content-Type", "text/plain; charset=utf-8");
  response.end(`Address: ${address}\nHostname: ${os.hostname()}\nVersion: ${version}\n`);
});

if (require.main === module) {
  server.listen(8080);
  // node is process 1 in the container and has to stop on its own when docker asks it to
  process.on("SIGTERM", () => server.close());
}

module.exports = server;
