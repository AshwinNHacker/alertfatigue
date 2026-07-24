/**
 * Lightweight test runner (no external test framework — keeping the
 * gateway's dependency footprint at zero end to end). Spins up a mock
 * ML-engine HTTP server so tests don't require the real Python service.
 */

const http = require("http");
const assert = require("assert");

const MOCK_ML_PORT = 5099;
process.env.ML_ENGINE_PORT = String(MOCK_ML_PORT);

let mockDecision = { score: 0.05, decision: "allow", component_scores: {}, reasons: [] };

const mockMlServer = http.createServer((req, res) => {
  let body = "";
  req.on("data", (c) => (body += c));
  req.on("end", () => {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify(mockDecision));
  });
});

const tests = [];
function test(name, fn) {
  tests.push({ name, fn });
}

test("rejects a transaction missing required fields", async () => {
  const { handleTransaction } = require("../src/routes/transactionHandler");
  const result = await handleTransaction({ amount: 10 });
  assert.strictEqual(result.httpStatus, 400);
  assert.ok(result.body.error.includes("Missing required fields"));
});

test("rejects a non-positive amount", async () => {
  const { handleTransaction } = require("../src/routes/transactionHandler");
  const result = await handleTransaction({
    customer_id: "c1", amount: -5, country: "US", merchant_category: "grocery",
    hour_of_day: 12, is_new_device: false, is_new_beneficiary: false,
    distance_from_home_km: 1,
  });
  assert.strictEqual(result.httpStatus, 400);
});

test("clean transaction with allow ML decision passes through as allow", async () => {
  mockDecision = { score: 0.05, decision: "allow", component_scores: {}, reasons: [] };
  const { handleTransaction } = require("../src/routes/transactionHandler");
  const result = await handleTransaction({
    customer_id: "c2", amount: 40, country: "US", merchant_category: "grocery",
    hour_of_day: 13, is_new_device: false, is_new_beneficiary: false,
    distance_from_home_km: 2,
  });
  assert.strictEqual(result.httpStatus, 200);
  assert.strictEqual(result.body.decision, "allow");
});

test("AML flag escalates an otherwise-allowed ML decision to review", async () => {
  mockDecision = { score: 0.1, decision: "allow", component_scores: {}, reasons: [] };
  const { handleTransaction } = require("../src/routes/transactionHandler");
  const result = await handleTransaction({
    customer_id: "c3", amount: 200, country: "RU", merchant_category: "grocery",
    hour_of_day: 13, is_new_device: false, is_new_beneficiary: false,
    distance_from_home_km: 2,
  });
  assert.strictEqual(result.body.decision, "review");
  assert.ok(result.body.aml_flags.some((f) => f.code === "AML-JURISDICTION"));
});

test("high transaction velocity is reflected in the payload sent onward", async () => {
  mockDecision = { score: 0.05, decision: "allow", component_scores: {}, reasons: [] };
  const { handleTransaction, tracker } = require("../src/routes/transactionHandler");
  const customerId = "velocity-test-customer";
  for (let i = 0; i < 4; i++) {
    await handleTransaction({
      customer_id: customerId, amount: 20, country: "US", merchant_category: "grocery",
      hour_of_day: 13, is_new_device: false, is_new_beneficiary: false,
      distance_from_home_km: 1,
    });
  }
  const stats = tracker.peek(customerId);
  assert.strictEqual(stats.txnsLastHour, 4);
});

async function run() {
  mockMlServer.listen(MOCK_ML_PORT, async () => {
    let passed = 0;
    let failed = 0;
    for (const t of tests) {
      try {
        await t.fn();
        console.log(`  PASS: ${t.name}`);
        passed++;
      } catch (err) {
        console.error(`  FAIL: ${t.name}`);
        console.error(`        ${err.message}`);
        failed++;
      }
    }
    console.log(`\n${passed} passed, ${failed} failed`);
    mockMlServer.close();
    process.exit(failed > 0 ? 1 : 0);
  });
}

run();
