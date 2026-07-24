/**
 * Core orchestration: for each incoming transaction, this
 *   1. records velocity stats for the customer
 *   2. runs AML screening
 *   3. calls the ML fraud-scoring engine
 *   4. combines everything into one final decision the caller (a core
 *      banking system, card processor, or payment rail) can act on
 */

const { VelocityTracker } = require("../rules/velocityTracker");
const { screenTransaction } = require("../services/amlScreening");
const { scoreTransaction } = require("../services/mlClient");

const REQUIRED_FIELDS = [
  "customer_id", "amount", "country", "merchant_category",
  "hour_of_day", "is_new_device", "is_new_beneficiary",
  "distance_from_home_km",
];

const tracker = new VelocityTracker();

function validateTransaction(txn) {
  const missing = REQUIRED_FIELDS.filter((f) => !(f in txn));
  if (missing.length > 0) {
    return `Missing required fields: ${missing.join(", ")}`;
  }
  if (typeof txn.amount !== "number" || txn.amount <= 0) {
    return "`amount` must be a positive number.";
  }
  return null;
}

async function handleTransaction(txn) {
  const validationError = validateTransaction(txn);
  if (validationError) {
    return { httpStatus: 400, body: { error: validationError } };
  }

  const velocityStats = tracker.record(txn.customer_id, txn.amount);
  const amlFlags = screenTransaction(txn, velocityStats);

  const mlPayload = {
    amount: txn.amount,
    country: txn.country,
    merchant_category: txn.merchant_category,
    hour_of_day: txn.hour_of_day,
    is_new_device: txn.is_new_device ? 1 : 0,
    is_new_beneficiary: txn.is_new_beneficiary ? 1 : 0,
    txns_last_1h: velocityStats.txnsLastHour,
    distance_from_home_km: txn.distance_from_home_km,
  };

  let mlResult;
  try {
    mlResult = await scoreTransaction(mlPayload);
  } catch (err) {
    // Fail-safe posture: if the ML engine is unreachable, fall back to
    // AML + velocity rules alone rather than silently allowing everything
    // or blocking everything outright.
    const amlBlocksAlone = amlFlags.some((f) => f.code === "AML-JURISDICTION");
    return {
      httpStatus: 200,
      body: {
        decision: amlBlocksAlone ? "review" : "allow",
        score: null,
        ml_engine_error: err.message,
        aml_flags: amlFlags,
        velocity: velocityStats,
        note: "ML engine unavailable — decision based on AML/velocity rules only.",
      },
    };
  }

  // Escalate the ML decision if AML rules independently found something.
  let finalDecision = mlResult.decision;
  if (amlFlags.length > 0 && finalDecision === "allow") {
    finalDecision = "review";
  }

  return {
    httpStatus: 200,
    body: {
      decision: finalDecision,
      score: mlResult.score,
      component_scores: mlResult.component_scores,
      reasons: mlResult.reasons,
      aml_flags: amlFlags,
      velocity: velocityStats,
    },
  };
}

module.exports = { handleTransaction, validateTransaction, tracker };
