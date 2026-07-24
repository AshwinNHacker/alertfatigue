"""Trains the AegisLedger fraud ensemble on synthetic data and pickles it
for the API service to load at startup.

Usage:
    python train.py
"""

from __future__ import annotations
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(__file__))

from data.generate_synthetic_transactions import generate_dataset
from models.ensemble import FraudEnsemble

MODEL_PATH = os.path.join(os.path.dirname(__file__), "trained_ensemble.pkl")


def main() -> None:
    print("Generating synthetic training data...")
    df = generate_dataset(n_legit=4000, n_fraud=200)

    print(f"Training ensemble on {len(df)} transactions ({df['label'].sum()} fraud)...")
    ensemble = FraudEnsemble()
    ensemble.fit(df)

    with open(MODEL_PATH, "wb") as fh:
        pickle.dump(ensemble, fh)
    print(f"Saved trained ensemble to {MODEL_PATH}")

    print("\nSanity check on a few examples:")
    for _, row in df.sample(5, random_state=1).iterrows():
        txn = row.drop("label").to_dict()
        decision = ensemble.evaluate(txn)
        print(f"  true_label={row['label']}  decision={decision.decision}  "
              f"score={decision.score}  components={decision.component_scores}")


if __name__ == "__main__":
    main()
