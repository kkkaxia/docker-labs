const assert = require("node:assert");
const os = require("node:os");
const test = require("node:test");

const server = require("./server");

test("the page names the address, the host and the version", async () => {
  await new Promise((ready) => server.listen(0, "127.0.0.1", ready));
  const page = await (await fetch(`http://127.0.0.1:${server.address().port}/`)).text();
  assert.equal(page, `Address: 127.0.0.1\nHostname: ${os.hostname()}\nVersion: unknown\n`);
  server.close();
});
