/**
 * Velocity rules — tracks recent transaction frequency and amount totals
 * per customer, in-memory. A production deployment would back this with
 * Redis or similar so state survives restarts and is shared across gateway
 * instances; the interface here is written so that swap is a one-file change.
 */

const WINDOW_MS = 60 * 60 * 1000; // 1 hour

class VelocityTracker {
  constructor() {
    /** @type {Map<string, {timestamp: number, amount: number}[]>} */
    this.history = new Map();
  }

  _prune(customerId, now) {
    const entries = this.history.get(customerId) || [];
    const fresh = entries.filter((e) => now - e.timestamp <= WINDOW_MS);
    this.history.set(customerId, fresh);
    return fresh;
  }

  /**
   * Records a transaction and returns velocity stats to feed into the
   * fraud-scoring request.
   */
  record(customerId, amount) {
    const now = Date.now();
    const fresh = this._prune(customerId, now);
    fresh.push({ timestamp: now, amount });
    this.history.set(customerId, fresh);

    return {
      txnsLastHour: fresh.length,
      amountLastHour: fresh.reduce((sum, e) => sum + e.amount, 0),
    };
  }

  /** Read current stats without recording a new transaction. */
  peek(customerId) {
    const now = Date.now();
    const fresh = this._prune(customerId, now);
    return {
      txnsLastHour: fresh.length,
      amountLastHour: fresh.reduce((sum, e) => sum + e.amount, 0),
    };
  }
}

module.exports = { VelocityTracker, WINDOW_MS };
