"""Deterministic, explainable rule-based checks.

Banking regulators and fraud/compliance teams generally require that at
least part of a fraud decision be explainable in plain language — a
pure black-box ML score is rarely enough on its own. This module provides
that transparent layer, and its firing reasons are surfaced directly to
the analyst dashboard.
"""

from __future__ import annotations
from dataclasses import dataclass

HIGH_RISK_COUNTRIES = {"NG", "RU"}
HIGH_RISK_MERCHANTS = {"crypto_exchange", "cash_advance", "gambling"}
STRUCTURING_LOWER_BOUND = 900
STRUCTURING_UPPER_BOUND = 999.99


@dataclass
class RuleResult:
    score: float  # 0.0 (clean) to 1.0 (max suspicion) contribution
    reasons: list[str]


def evaluate(transaction: dict) -> RuleResult:
    score = 0.0
    reasons: list[str] = []

    if transaction.get("is_new_device") and transaction.get("amount", 0) > 500:
        score += 0.3
        reasons.append("Large transaction from a device never seen for this customer.")

    if transaction.get("txns_last_1h", 0) >= 5:
        score += 0.35
        reasons.append(f"{transaction['txns_last_1h']} transactions in the last hour (velocity spike).")

    if transaction.get("country") in HIGH_RISK_COUNTRIES:
        score += 0.2
        reasons.append(f"Transaction originates from a high-risk jurisdiction ({transaction.get('country')}).")

    if transaction.get("merchant_category") in HIGH_RISK_MERCHANTS:
        score += 0.1
        reasons.append(f"High-risk merchant category: {transaction.get('merchant_category')}.")

    amount = transaction.get("amount", 0)
    if STRUCTURING_LOWER_BOUND <= amount <= STRUCTURING_UPPER_BOUND:
        score += 0.25
        reasons.append("Amount sits just under a common reporting threshold (possible structuring).")

    if transaction.get("is_new_beneficiary") and amount > 700:
        score += 0.15
        reasons.append("Large transfer to a beneficiary never paid before.")

    hour = transaction.get("hour_of_day", 12)
    if hour in (1, 2, 3, 4):
        score += 0.1
        reasons.append(f"Transaction initiated at an unusual hour ({hour}:00).")

    if transaction.get("distance_from_home_km", 0) > 1000:
        score += 0.2
        reasons.append(
            f"Transaction location is {transaction['distance_from_home_km']:.0f} km "
            "from the customer's usual activity area."
        )

    return RuleResult(score=min(score, 1.0), reasons=reasons)
