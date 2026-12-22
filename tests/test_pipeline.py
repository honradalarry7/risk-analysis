"""End-to-end test: pipeline on a temp database, then the API on top of it."""
import os
import sys
import tempfile

TMP = tempfile.mkdtemp()
os.environ["CHURN_DB"] = os.path.join(TMP, "data", "test.db")
os.environ["CHURN_MODELS"] = os.path.join(TMP, "models")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from app import app, retention_action  # noqa: E402
from churn.features import build_features, load_frame  # noqa: E402
from churn.generate_data import generate  # noqa: E402
from churn.score import score  # noqa: E402
from churn.train import train  # noqa: E402

N = 1500


@pytest.fixture(scope="module")
def client():
    generate(n=N)
    report = train()
    bands = score()
    assert sum(bands.values()) == N
    assert all(m["roc_auc"] > 0.7 for m in report["models"])
    return app.test_client()


def test_features_are_numeric_and_complete(client):
    X = build_features(load_frame())
    assert len(X) == N
    assert not X.isnull().any().any()


def test_summary(client):
    data = client.get("/api/summary").get_json()
    assert data["totals"]["customers"] == N
    assert sum(b["customers"] for b in data["bands"]) == N
    assert len(data["contracts"]) == 3


def test_customers_filter_and_paging(client):
    data = client.get("/api/customers?band=high&size=5").get_json()
    assert len(data["items"]) <= 5
    assert all(c["risk_band"] == "high" for c in data["items"])
    probs = [c["churn_probability"] for c in data["items"]]
    assert probs == sorted(probs, reverse=True)


def test_models_endpoint(client):
    data = client.get("/api/models").get_json()
    assert data["best"] in [m["name"] for m in data["models"]]


def test_retention_action_rules():
    row = {"risk_band": "high", "late_payments": 0, "support_calls": 0, "contract": "Month-to-month"}
    assert retention_action(row) == "Offer 12-month contract discount"
    assert retention_action(dict(row, late_payments=3)) == "Payment plan outreach"
    assert retention_action(dict(row, risk_band="low")) == "No action"
