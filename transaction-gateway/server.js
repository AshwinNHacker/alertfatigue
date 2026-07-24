/**
 * AegisLedger Transaction Gateway
 *
 * A zero-dependency Node.js HTTP service that sits in front of a bank's
 * core transaction flow: it ingests each transaction, checks velocity
 * and AML rules, forwards it to the Python ML fraud-scoring engine, and
 * returns one consolidated allow/review/block decision.
 *
 * Run with:
 *   node server.js
 *
 * Requires the ML engine (../ml-engine) to be running on port 5001
 * (configurable via ML_ENGINE_HOST / ML_ENGINE_PORT env vars).
 */

const http = require("http");
const { handleTransaction } = require("./src/routes/transactionHandler");

const PORT = process.env.GATEWAY_PORT || 4000;
const MAX_BODY_BYTES = 1024 * 1024; // 1MB — reject anything larger to limit DoS surface

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    let size = 0;
    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY_BYTES) {
        reject(new Error("Request body too large"));
        req.destroy();
        return;
      }
      data += chunk;
    });
    req.on("end", () => resolve(data));
    req.on("error", reject);
  });
}

function sendJson(res, statusCode, body) {
  const payload = JSON.stringify(body);
  res.writeHead(statusCode, {
    "Content-Type": "application/json",
    "Content-Length": Buffer.byteLength(payload),
  });
  res.end(payload);
}

const server = http.createServer(async (req, res) => {
  if (req.method === "GET" && req.url === "/health") {
    sendJson(res, 200, { status: "ok", service: "aegisledger-transaction-gateway" });
    return;
  }

  if (req.method === "POST" && req.url === "/transactions") {
    try {
      const rawBody = await readBody(req);
      let txn;
      try {
        txn = JSON.parse(rawBody);
      } catch {
        sendJson(res, 400, { error: "Request body must be valid JSON." });
        return;
      }
      const result = await handleTransaction(txn);
      sendJson(res, result.httpStatus, result.body);
    } catch (err) {
      sendJson(res, 500, { error: err.message });
    }
    return;
  }

  sendJson(res, 404, { error: "Not found" });
});

server.listen(PORT, () => {
  console.log(`AegisLedger transaction gateway listening on port ${PORT}`);
});

module.exports = server;
