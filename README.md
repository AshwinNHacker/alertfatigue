# AegisLedger

**A real-time transaction fraud & AML detection platform for banking — polyglot by design, explainable by default.**

Built to answer the question a bank's fraud team actually asks: *"why*
was this transaction flagged, and can we trust it enough to automate
the decision?"* AegisLedger blends transparent rules, unsupervised
anomaly detection, and a supervised classifier into one explainable
risk decision, fronted by a lightweight transaction gateway that stays
safe even when the ML layer is unavailable.

## Why this exists

Real banking fraud systems can't be a single black-box model — they
need to combine known red flags (transparent, regulator-friendly rules),
statistical anomaly detection (to catch fraud nobody has labeled yet),
and supervised learning (precise on known typologies) — and every
decision needs a plain-language reason attached to it. AegisLedger is a
working, from-scratch demonstration of that architecture, end to end.

## What it does

- Scores each transaction against **card testing, account takeover, and
  structuring/smurfing** patterns
- Runs **AML screening** (jurisdiction checks, structuring-threshold
  detection, cumulative-amount monitoring)
- Tracks **per-customer transaction velocity** in real time
- Returns an **allow / review / block** decision with human-readable
  reasons for every flag
- **Fails safe**: if the ML engine goes down, the gateway still applies
  AML + velocity rules instead of silently allowing every transaction

## Architecture

Two services, three models, one decision. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full diagram and
rationale; [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md) for what's in
and out of scope.

```
Dashboard (HTML/JS) → Transaction Gateway (Node.js, zero deps) → ML Fraud Engine (Python/Flask + scikit-learn)
```

## Quick start

**1. Train and start the ML engine (Python):**
```bash
cd ml-engine
pip install -r requirements.txt
python train.py        # trains on synthetic data, saves trained_ensemble.pkl
python app.py           # serves on :5001
```

**2. Start the transaction gateway (Node.js, zero dependencies — no `npm install` needed):**
```bash
cd transaction-gateway
node server.js          # serves on :4000
```

**3. Open the dashboard:**
```bash
cd dashboard
python3 -m http.server 8080   # or just open index.html directly
```
Then visit `http://localhost:8080` and submit a test transaction.

**Or test the gateway directly:**
```bash
curl -X POST http://localhost:4000/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust-001", "amount": 2500, "country": "NG",
    "merchant_category": "crypto_exchange", "hour_of_day": 3,
    "is_new_device": true, "is_new_beneficiary": true,
    "distance_from_home_km": 6000
  }'
```

Sample response:
```json
{
  "decision": "block",
  "score": 0.93,
  "component_scores": { "rule_based": 1.0, "anomaly": 0.71, "supervised": 1.0 },
  "reasons": [
    "Large transaction from a device never seen for this customer.",
    "Transaction originates from a high-risk jurisdiction (NG).",
    "High-risk merchant category: crypto_exchange.",
    "Closely matches previously confirmed fraud patterns."
  ],
  "aml_flags": [{"code": "AML-JURISDICTION", "message": "Counterparty jurisdiction (NG) is on the high-risk watch list."}]
}
```

## Testing

```bash
# ML engine (Python)
cd ml-engine && python -m pytest tests/ -v

# Transaction gateway (Node.js, no framework needed)
cd transaction-gateway && node tests/run_tests.js
```

Both suites are green on a synthetic benchmark (precision/recall of 1.0
on the bundled synthetic dataset) — note that's expected on synthetic
data with clearly separable fraud patterns, and real-world performance
should always be validated against your own historical transaction
data before production use.

## Project layout

```
ml-engine/            Python — Flask API + 3-model fraud ensemble
  models/
    rule_based.py      Transparent rule engine (13 explainable checks)
    anomaly_model.py    IsolationForest — unsupervised outlier detection
    supervised_model.py GradientBoostingClassifier — trained on labeled fraud
    ensemble.py         Weighted blend + decision thresholds
  train.py              Trains all models on synthetic data
  app.py                Flask API (/score, /health)

transaction-gateway/  Node.js — zero-dependency transaction orchestration
  server.js             HTTP server (/transactions, /health)
  src/rules/            In-memory velocity tracking
  src/services/         AML screening + ML engine client

dashboard/            Static HTML/JS analyst UI

docs/                 Threat model + architecture rationale
```

## Important disclosures

- **All data is synthetic.** No real account, card, or customer data
  is used anywhere in this project.
- **The AML jurisdiction list is illustrative only** and is not a real
  sanctions list — see `docs/THREAT_MODEL.md`.
- This is a **portfolio/demonstration project**, not a certified or
  audited compliance system. See the Threat Model doc for what's
  explicitly out of scope before considering any production use.

## License

MIT
