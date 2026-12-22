"""Train and compare churn models, keep the one with the best ROC-AUC."""
import json
import os
from datetime import datetime

import joblib
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .db import MODEL_DIR
from .features import build_features, load_frame


def candidates(seed):
    return [
        ("Logistic Regression", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))),
        ("Random Forest", RandomForestClassifier(n_estimators=200, min_samples_leaf=5, random_state=seed)),
        ("Gradient Boosting", GradientBoostingClassifier(random_state=seed)),
    ]


def train(seed=42):
    df = load_frame()
    X, y = build_features(df), df["churned"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=seed, stratify=y)

    results, fitted = [], {}
    for name, model in candidates(seed):
        model.fit(X_tr, y_tr)
        proba = model.predict_proba(X_te)[:, 1]
        pred = proba >= 0.5
        fitted[name] = model
        results.append({
            "name": name,
            "roc_auc": round(float(roc_auc_score(y_te, proba)), 4),
            "precision": round(float(precision_score(y_te, pred)), 4),
            "recall": round(float(recall_score(y_te, pred)), 4),
        })

    best = max(results, key=lambda r: r["roc_auc"])["name"]
    if not os.path.isdir(MODEL_DIR):
        os.makedirs(MODEL_DIR)
    joblib.dump(fitted[best], os.path.join(MODEL_DIR, "model.pkl"))
    report = {
        "best": best,
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "train_rows": len(X_tr),
        "test_rows": len(X_te),
        "models": results,
    }
    with open(os.path.join(MODEL_DIR, "metrics.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    return report


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
