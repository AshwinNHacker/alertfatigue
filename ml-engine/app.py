"""AegisLedger ML Engine — HTTP API around the fraud detection ensemble.

Run with:
    python app.py

Then:
    curl -X POST http://localhost:5001/score -H "Content-Type: application/json" \\
      -d '{"amount": 1500, "country": "NG", "merchant_category": "crypto_exchange", ...}'
"""

from __future__ import annotations
import os
import pickle
import sys

from flask import Flask, request, jsonify

sys.path.insert(0, os.path.dirname(__file__))

MODEL_PATH = os.path.join(os.path.dirname(__file__), "trained_ensemble.pkl")

app = Flask(__name__)
_ensemble = None


def get_ensemble():
    global _ensemble
    if _ensemble is None:
        if not os.path.exists(MODEL_PATH):
            raise RuntimeError(
                "No trained model found. Run `python train.py` first to "
                "generate trained_ensemble.pkl."
            )
        with open(MODEL_PATH, "rb") as fh:
            _ensemble = pickle.load(fh)
    return _ensemble


REQUIRED_FIELDS = [
    "amount", "country", "merchant_category", "hour_of_day",
    "is_new_device", "is_new_beneficiary", "txns_last_1h",
    "distance_from_home_km",
]


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/score", methods=["POST"])
def score():
    txn = request.get_json(force=True, silent=True)
    if txn is None:
        return jsonify({"error": "Request body must be JSON."}), 400

    missing = [f for f in REQUIRED_FIELDS if f not in txn]
    if missing:
        return jsonify({"error": f"Missing required fields: {missing}"}), 400

    try:
        ensemble = get_ensemble()
        decision = ensemble.evaluate(txn)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 500

    return jsonify({
        "score": decision.score,
        "decision": decision.decision,
        "component_scores": decision.component_scores,
        "reasons": decision.reasons,
    })


if __name__ == "__main__":
    get_ensemble()  # fail fast at startup if the model isn't trained yet
    app.run(host="0.0.0.0", port=5001, debug=False)
