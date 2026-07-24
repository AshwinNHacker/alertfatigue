/**
 * Client for the Python ML engine's /score endpoint. Kept dependency-free
 * (uses Node's built-in http module) so the gateway has no third-party
 * packages to audit or patch.
 */

const http = require("http");

const ML_ENGINE_HOST = process.env.ML_ENGINE_HOST || "localhost";
const ML_ENGINE_PORT = process.env.ML_ENGINE_PORT || 5001;
const REQUEST_TIMEOUT_MS = 2000;

/**
 * @param {object} transaction
 * @returns {Promise<{score: number, decision: string, component_scores: object, reasons: string[]}>}
 */
function scoreTransaction(transaction) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify(transaction);
    const req = http.request(
      {
        host: ML_ENGINE_HOST,
        port: ML_ENGINE_PORT,
        path: "/score",
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Content-Length": Buffer.byteLength(body),
        },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let data = "";
        res.on("data", (chunk) => (data += chunk));
        res.on("end", () => {
          if (res.statusCode !== 200) {
            reject(new Error(`ML engine returned status ${res.statusCode}: ${data}`));
            return;
          }
          try {
            resolve(JSON.parse(data));
          } catch (err) {
            reject(new Error(`Failed to parse ML engine response: ${err.message}`));
          }
        });
      }
    );

    req.on("timeout", () => {
      req.destroy(new Error("ML engine request timed out"));
    });
    req.on("error", reject);
    req.write(body);
    req.end();
  });
}

module.exports = { scoreTransaction };
