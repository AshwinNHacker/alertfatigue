# Threat Model

AegisLedger is designed around the fraud and financial-crime risks that
banks and payment providers face at the transaction layer. This document
states what it defends against, and — just as importantly — what it does
not.

## In scope

| Threat | Mitigation in AegisLedger |
|---|---|
| Card testing (many small transactions to validate stolen card numbers) | Velocity tracker + supervised model trained on card-testing patterns |
| Account takeover (attacker gains access, drains funds) | New-device + new-beneficiary + distance-from-home rules, anomaly model |
| Structuring / smurfing (splitting transactions to dodge reporting thresholds) | Rule-based structuring-window check, cumulative-amount AML check |
| Sanctioned / high-risk jurisdiction exposure | AML jurisdiction screening (illustrative list — see below) |
| Novel/unseen fraud typologies | Unsupervised anomaly model, which doesn't depend on prior labels |
| ML engine unavailability | Gateway fails safe: falls back to AML + velocity rules rather than allowing everything |
| Oversized/malformed request DoS | Gateway enforces a request body size cap and strict JSON validation |

## Explicitly out of scope

- **Real sanctions/PEP screening.** The AML jurisdiction list in
  `transaction-gateway/src/services/amlScreening.js` is illustrative only. A real deployment must
  integrate a licensed screening provider (OFAC, UN, EU consolidated
  lists) — this project does not ship one, and the hardcoded list must
  never be treated as authoritative.
- **Authentication/authorization.** This is a scoring engine, not a
  full banking platform. It assumes it sits behind an internal network
  boundary and an API gateway that already handles service-to-service
  auth (mTLS, OAuth2 client credentials, etc.).
- **Data-at-rest encryption / PCI-DSS scope.** No transaction data is
  persisted by this project as shipped (the velocity tracker is
  in-memory only). A production deployment handling real cardholder
  data must independently satisfy PCI-DSS storage, encryption, and
  key-management requirements.
- **Model adversarial robustness.** The supervised model is not
  hardened against adversarial examples crafted specifically to evade
  it; a well-resourced attacker who can query the model repeatedly
  could probe for its decision boundary.

## Design principles

1. **Explainability first.** Every decision carries a list of
   human-readable reasons — required for both fraud analysts and
   regulators.
2. **No single point of failure in the decision.** Three independent
   detection approaches (rules, unsupervised, supervised) are blended;
   an attacker who defeats one still has to defeat the other two.
3. **Fail safe, not fail open or fail closed.** If the ML engine is
   unreachable, the system degrades to AML/velocity rules rather than
   either allowing everything or blocking all traffic outright.
4. **Minimal attack surface in the gateway.** The transaction gateway
   has zero third-party npm dependencies, reducing the supply-chain
   surface of the most externally-exposed component.
