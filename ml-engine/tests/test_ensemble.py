import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.generate_synthetic_transactions import generate_dataset
from models.ensemble import FraudEnsemble
from models import rule_based


def _fitted_ensemble():
    df = generate_dataset(n_legit=1000, n_fraud=60)
    return FraudEnsemble().fit(df)


def test_obviously_clean_transaction_is_allowed():
    ensemble = _fitted_ensemble()
    txn = {
        "amount": 32.50, "country": "US", "merchant_category": "grocery",
        "hour_of_day": 13, "is_new_device": 0, "is_new_beneficiary": 0,
        "txns_last_1h": 1, "distance_from_home_km": 2,
    }
    decision = ensemble.evaluate(txn)
    assert decision.decision == "allow"
    assert decision.score < 0.5


def test_obviously_fraudulent_transaction_is_blocked():
    ensemble = _fitted_ensemble()
    txn = {
        "amount": 2500, "country": "NG", "merchant_category": "crypto_exchange",
        "hour_of_day": 3, "is_new_device": 1, "is_new_beneficiary": 1,
        "txns_last_1h": 8, "distance_from_home_km": 6000,
    }
    decision = ensemble.evaluate(txn)
    assert decision.decision == "block"
    assert len(decision.reasons) > 0


def test_rule_based_flags_structuring_amount():
    txn = {
        "amount": 950, "is_new_device": 0, "txns_last_1h": 1,
        "is_new_beneficiary": 0, "hour_of_day": 12, "distance_from_home_km": 1,
        "country": "US", "merchant_category": "cash_advance",
    }
    result = rule_based.evaluate(txn)
    assert any("structuring" in r.lower() for r in result.reasons)


def test_ensemble_must_be_fit_before_scoring():
    ensemble = FraudEnsemble()
    try:
        ensemble.evaluate({"amount": 10})
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass
