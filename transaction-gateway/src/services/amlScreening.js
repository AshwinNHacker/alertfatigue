/**
 * AML (Anti-Money-Laundering) screening.
 *
 * This is an illustrative rule set modeled on common AML control
 * categories — it is NOT a real sanctions list and must never be used
 * as one. A production deployment would integrate a licensed sanctions/
 * PEP (Politically Exposed Person) screening provider (OFAC, UN, EU
 * consolidated lists, etc.) rather than a hardcoded array.
 */

// Illustrative only — replace with a real, licensed sanctions data feed.
const HIGH_RISK_JURISDICTIONS = new Set(["NG", "RU", "KP", "IR"]);

const STRUCTURING_WINDOW = { min: 9000, max: 9999.99 }; // just under common $10k reporting threshold

function screenTransaction(transaction, velocityStats) {
  const flags = [];

  if (HIGH_RISK_JURISDICTIONS.has(transaction.country)) {
    flags.push({
      code: "AML-JURISDICTION",
      message: `Counterparty jurisdiction (${transaction.country}) is on the high-risk watch list.`,
    });
  }

  if (
    transaction.amount >= STRUCTURING_WINDOW.min &&
    transaction.amount <= STRUCTURING_WINDOW.max
  ) {
    flags.push({
      code: "AML-STRUCTURING",
      message: "Transaction amount sits just under a common regulatory reporting threshold.",
    });
  }

  if (velocityStats.amountLastHour >= STRUCTURING_WINDOW.min) {
    flags.push({
      code: "AML-AGGREGATE-STRUCTURING",
      message: `Cumulative transactions this hour ($${velocityStats.amountLastHour.toFixed(2)}) approach a reporting threshold even though no single transaction does.`,
    });
  }

  return flags;
}

module.exports = { screenTransaction, HIGH_RISK_JURISDICTIONS };
