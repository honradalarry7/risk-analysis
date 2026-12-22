"""Batch-score every customer and write the results to the `scores` table."""
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd

from .db import MODEL_DIR, connect
from .features import build_features, load_frame

HIGH, MEDIUM = 0.6, 0.3


def score():
    model = joblib.load(os.path.join(MODEL_DIR, "model.pkl"))
    df = load_frame()
    proba = model.predict_proba(build_features(df))[:, 1]
    scores = pd.DataFrame({
        "customer_id": df["customer_id"],
        "churn_probability": np.round(proba, 4),
        "risk_band": np.where(proba >= HIGH, "high", np.where(proba >= MEDIUM, "medium", "low")),
        "scored_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    conn = connect()
    scores.to_sql("scores", conn, if_exists="replace", index=False)
    conn.close()
    return scores["risk_band"].value_counts().to_dict()


if __name__ == "__main__":
    print(score())
