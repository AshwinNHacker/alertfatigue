"""Generates synthetic labeled banking-transaction data for training and
demoing AegisLedger's fraud models.

This is entirely synthetic — no real account, card, or customer data is
used anywhere in this project. Fraud patterns are modeled after publicly
known typologies (card testing, account takeover, structuring) so the
models have something realistic to learn from.
"""

from __future__ import annotations
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)

COUNTRIES = ["US", "GB", "DE", "IN", "SG", "NG", "RU", "BR", "CN", "AE"]
HIGH_RISK_COUNTRIES = {"NG", "RU"}  # illustrative only, not a real risk list

MERCHANT_CATEGORIES = [
    "grocery", "electronics", "travel", "gambling", "crypto_exchange",
    "utilities", "restaurant", "jewelry", "cash_advance", "online_retail",
]


def _make_legit_row(customer_id: int) -> dict:
    return {
        "customer_id": customer_id,
        "amount": round(float(RNG.gamma(2.0, 40.0)), 2),
        "country": RNG.choice(COUNTRIES, p=[.35, .15, .1, .12, .08, .02, .02, .06, .06, .04]),
        "merchant_category": RNG.choice(MERCHANT_CATEGORIES, p=[.25, .1, .08, .02, .02, .15, .2, .03, .02, .13]),
        "hour_of_day": int(RNG.normal(14, 4)) % 24,
        "is_new_device": int(RNG.random() < 0.03),
        "is_new_beneficiary": int(RNG.random() < 0.05),
        "txns_last_1h": RNG.poisson(0.4),
        "distance_from_home_km": round(float(RNG.exponential(15)), 1),
        "label": 0,
    }


def _make_fraud_row(customer_id: int) -> dict:
    pattern = RNG.choice(["card_testing", "account_takeover", "structuring"])
    if pattern == "card_testing":
        amount = round(float(RNG.uniform(1, 5)), 2)
        txns_last_1h = int(RNG.integers(5, 20))
        is_new_device = 1
        merchant = RNG.choice(["online_retail", "crypto_exchange"])
        distance = round(float(RNG.uniform(500, 8000)), 1)
    elif pattern == "account_takeover":
        amount = round(float(RNG.uniform(800, 5000)), 2)
        txns_last_1h = int(RNG.integers(1, 4))
        is_new_device = 1
        merchant = RNG.choice(["electronics", "jewelry", "cash_advance"])
        distance = round(float(RNG.uniform(1000, 10000)), 1)
    else:  # structuring
        amount = round(float(RNG.uniform(900, 999)), 2)  # just under common reporting thresholds
        txns_last_1h = int(RNG.integers(2, 6))
        is_new_device = int(RNG.random() < 0.3)
        merchant = "cash_advance"
        distance = round(float(RNG.exponential(20)), 1)

    return {
        "customer_id": customer_id,
        "amount": amount,
        "country": RNG.choice(list(HIGH_RISK_COUNTRIES) + ["US", "CN"]),
        "merchant_category": merchant,
        "hour_of_day": int(RNG.choice([1, 2, 3, 4, 23])),
        "is_new_device": is_new_device,
        "is_new_beneficiary": int(RNG.random() < 0.8),
        "txns_last_1h": txns_last_1h,
        "distance_from_home_km": distance,
        "label": 1,
    }


def generate_dataset(n_legit: int = 4000, n_fraud: int = 200) -> pd.DataFrame:
    rows = [_make_legit_row(i) for i in range(n_legit)]
    rows += [_make_fraud_row(n_legit + i) for i in range(n_fraud)]
    df = pd.DataFrame(rows)
    return df.sample(frac=1, random_state=42).reset_index(drop=True)


if __name__ == "__main__":
    df = generate_dataset()
    df.to_csv("ml-engine/data/synthetic_transactions.csv", index=False)
    print(f"Wrote {len(df)} rows ({df['label'].sum()} fraudulent)")
