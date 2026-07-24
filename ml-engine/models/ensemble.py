"""Combines three independent detection approaches into one fraud-risk
decision, weighted so that no single model's blind spot sinks the whole
system:

  - rule_based:  transparent, regulator-explainable, catches known red flags
  - anomaly:     unsupervised, catches novel patterns no one has labeled yet
  - supervised:  learns precisely from confirmed past fraud typologies

The final score is a weighted blend, and every contributing reason is
surfaced — this project treats explainability as a first-class output,
not an afterthought, since fraud analysts and regulators both need to
know *why* a transaction was flagged, not just that it was.
"""

from __future__ import annotations
from dataclasses import dataclass, field

from models import rule_based
from models.anomaly_model import AnomalyModel
from models.supervised_model import SupervisedModel

WEIGHTS = {"rule_based": 0.35, "anomaly": 0.25, "supervised": 0.40}

DECISION_THRESHOLDS = {
    "block": 0.80,
    "review": 0.50,
    "allow": 0.0,
}


@dataclass
class FraudDecision:
    score: float
    decision: str  # "block" | "review" | "allow"
    component_scores: dict[str, float]
    reasons: list[str] = field(default_factory=list)


class FraudEnsemble:
    def __init__(self):
        self.anomaly_model = AnomalyModel()
        self.supervised_model = SupervisedModel()
        self._fitted = False

    def fit(self, df) -> "FraudEnsemble":
        self.anomaly_model.fit(df)
        self.supervised_model.fit(df)
        self._fitted = True
        return self

    def evaluate(self, transaction: dict) -> FraudDecision:
        if not self._fitted:
            raise RuntimeError("FraudEnsemble must be fit before evaluating.")

        rule_result = rule_based.evaluate(transaction)
        anomaly_score = self.anomaly_model.score(transaction)
        supervised_score = self.supervised_model.score(transaction)

        component_scores = {
            "rule_based": rule_result.score,
            "anomaly": anomaly_score,
            "supervised": supervised_score,
        }

        blended = sum(WEIGHTS[k] * v for k, v in component_scores.items())

        if blended >= DECISION_THRESHOLDS["block"]:
            decision = "block"
        elif blended >= DECISION_THRESHOLDS["review"]:
            decision = "review"
        else:
            decision = "allow"

        reasons = list(rule_result.reasons)
        if anomaly_score > 0.7:
            reasons.append("Transaction pattern is statistically anomalous versus this customer's normal behavior.")
        if supervised_score > 0.7:
            reasons.append("Closely matches previously confirmed fraud patterns.")

        return FraudDecision(
            score=round(blended, 4),
            decision=decision,
            component_scores={k: round(v, 4) for k, v in component_scores.items()},
            reasons=reasons,
        )
