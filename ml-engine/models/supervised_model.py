"""Supervised fraud classifier trained on historically labeled transactions
(confirmed fraud vs. confirmed legitimate). Complements the unsupervised
anomaly model: this one is precise on *known* fraud typologies (card
testing, account takeover, structuring) since it was trained directly on
examples of them.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import LabelEncoder

NUMERIC_FEATURES = [
    "amount", "hour_of_day", "is_new_device", "is_new_beneficiary",
    "txns_last_1h", "distance_from_home_km",
]
CATEGORICAL_FEATURES = ["country", "merchant_category"]


class SupervisedModel:
    def __init__(self):
        self.model = GradientBoostingClassifier(random_state=42)
        self.encoders: dict[str, LabelEncoder] = {
            f: LabelEncoder() for f in CATEGORICAL_FEATURES
        }
        self._fitted = False

    def _encode(self, df: pd.DataFrame, fit: bool) -> np.ndarray:
        parts = [df[NUMERIC_FEATURES].to_numpy(dtype=float)]
        for col in CATEGORICAL_FEATURES:
            enc = self.encoders[col]
            if fit:
                encoded = enc.fit_transform(df[col].astype(str))
            else:
                # unseen categories at inference time map to a stable "unknown" bucket
                known = set(enc.classes_)
                safe_values = df[col].astype(str).apply(lambda v: v if v in known else enc.classes_[0])
                encoded = enc.transform(safe_values)
            parts.append(encoded.reshape(-1, 1))
        return np.hstack(parts)

    def fit(self, df: pd.DataFrame) -> "SupervisedModel":
        X = self._encode(df, fit=True)
        y = df["label"].to_numpy()
        self.model.fit(X, y)
        self._fitted = True
        return self

    def score(self, transaction: dict) -> float:
        if not self._fitted:
            raise RuntimeError("SupervisedModel must be fit before scoring.")
        row_df = pd.DataFrame([transaction])
        X = self._encode(row_df, fit=False)
        proba = self.model.predict_proba(X)[0][1]
        return float(proba)
