# Architecture

```
                    ┌─────────────────────┐
                    │   Analyst Dashboard   │  (HTML/JS)
                    │  dashboard/index.html │
                    └──────────┬───────────┘
                               │ HTTP
                               ▼
                    ┌──────────────────────┐
   core banking  ──▶│  Transaction Gateway  │  (Node.js, zero deps)
   system/rail      │  transaction-gateway/ │
                    │  - velocity tracking  │
                    │  - AML screening      │
                    │  - fail-safe fallback │
                    └──────────┬───────────┘
                               │ HTTP (JSON)
                               ▼
                    ┌──────────────────────┐
                    │     ML Fraud Engine   │  (Python, Flask)
                    │      ml-engine/       │
                    │  ┌────────────────┐   │
                    │  │  rule_based    │   │
                    │  ├────────────────┤   │
                    │  │  anomaly_model │   │ IsolationForest
                    │  ├────────────────┤   │
                    │  │ supervised_model│  │ GradientBoosting
                    │  └───────┬────────┘   │
                    │          ▼            │
                    │   weighted ensemble    │
                    └──────────────────────┘
```

## Why two languages, three models

**Two services, two languages** — not for novelty, but because each
component's job favors a different tool:

- The **transaction gateway** needs to be lightweight, fast to start,
  and easy to audit line-by-line for a security review — hence Node.js
  with zero third-party dependencies, doing simple orchestration
  (velocity counting, AML list checks, calling out to the ML engine).
- The **ML engine** needs a mature data-science ecosystem — hence
  Python with scikit-learn, where IsolationForest and
  GradientBoostingClassifier are one import away.

**Three models, one ensemble** — because each model type has a
different blind spot:

- **Rule-based** is fully transparent (required for regulatory
  explainability) but only catches patterns someone thought to write
  a rule for.
- **Unsupervised anomaly detection** catches genuinely novel fraud
  patterns, at the cost of more false positives on legitimately unusual
  (but not fraudulent) customer behavior.
- **Supervised classification** is precise on known fraud typologies
  it was trained on, but blind to anything it's never seen labeled
  examples of.

Blending all three means an attacker has to simultaneously evade a
transparent rule set, a statistical outlier detector, and a pattern
classifier trained on historical fraud — rather than just defeating
one model.

## Data flow for one transaction

1. Core banking system POSTs a transaction to the gateway's
   `/transactions` endpoint.
2. The gateway records it in the in-memory velocity tracker (per
   customer) and runs AML jurisdiction/structuring checks.
3. The gateway forwards an enriched payload (including the freshly
   computed velocity stats) to the ML engine's `/score` endpoint.
4. The ML engine runs all three models, blends their scores, and
   returns a decision (`allow` / `review` / `block`) with reasons.
5. The gateway combines the ML decision with its own AML flags
   (escalating `allow` → `review` if AML rules fired independently)
   and returns one final decision to the caller.
6. The dashboard (or any consumer) can call the same endpoint directly
   to visualize the decision and reasons for an analyst.

## Extending it

- **New fraud typology discovered?** Add a rule to
  `ml-engine/models/rule_based.py` — no retraining needed, and it's
  live immediately.
- **New jurisdiction to screen?** Update
  `transaction-gateway/src/services/amlScreening.js` (or better, swap
  it for a real licensed data feed — see the Threat Model doc).
- **New cloud/data source?** The ML engine's `/score` contract is
  provider-agnostic — anything that can POST the required JSON fields
  can use it, including batch reprocessing jobs.
