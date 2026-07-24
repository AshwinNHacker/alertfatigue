"""Unsupervised anomaly detector.

Fraud patterns evolve faster than labeled data can be collected, so
AegisLedger doesn't rely solely on supervised learning. This model learns
what a customer base's *normal* transaction behavior looks like and flags
statistical outliers — catching novel fraud patterns the supervised model
was never trained to recognize.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "amount", "hour_of_day", "is_new_device", "is_new_beneficiary",
    "txns_last_1h", "distance_from_home_km",
]


class AnomalyModel:
    def __init__(self, contamination: float = 0.05):
        self.scaler = StandardScaler()
        self.model = IsolationForest(
            n_estimators=200, contamination=contamination, random_state=42
        )
        self._fitted = False

    def fit(self, df: pd.DataFrame) -> "AnomalyModel":
        X = df[FEATURES].to_numpy(dtype=float)
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled)
        self._fitted = True
        return self

    def score(self, transaction: dict) -> float:
        """Returns an anomaly score in [0, 1], where 1 = highly anomalous."""
        if not self._fitted:
            raise RuntimeError("AnomalyModel must be fit before scoring.")
        row = np.array([[transaction.get(f, 0) for f in FEATURES]], dtype=float)
        row_scaled = self.scaler.transform(row)
        # decision_function: higher = more normal. Convert to a 0-1 "risk" score.
        raw = self.model.decision_function(row_scaled)[0]
        # Empirically raw scores sit roughly in [-0.3, 0.3]; clip + rescale.
        normalized = 1 - ((raw + 0.3) / 0.6)
        return float(np.clip(normalized, 0.0, 1.0))
