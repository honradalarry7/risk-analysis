"""Generate synthetic CRM and billing tables for a fictional telecom operator.

No real customer data is used. Churn is drawn from a logistic function of the
customer attributes, so the models have a real signal to learn.
"""
import numpy as np
import pandas as pd

from .db import connect
from .features import CATS


def generate(n=5000, seed=42):
    rng = np.random.RandomState(seed)
    contract = rng.choice(CATS["contract"], n, p=[0.55, 0.25, 0.20])
    internet = rng.choice(CATS["internet_service"], n, p=[0.20, 0.35, 0.45])
    payment = rng.choice(CATS["payment_method"], n)
    region = rng.choice(CATS["region"], n)
    tenure = rng.randint(1, 73, n)
    support = rng.poisson(1.5, n)
    late = rng.poisson(0.6, n)
    monthly = 20 + 25 * (internet == "DSL") + 50 * (internet == "Fiber") + rng.normal(0, 8, n)
    monthly = np.round(np.clip(monthly, 15, None), 2)

    z = (-1.2 - 0.04 * tenure
         + 1.3 * (contract == "Month-to-month") - 0.8 * (contract == "Two year")
         + 0.35 * support + 0.45 * late + 0.015 * (monthly - 60)
         + 0.5 * (payment == "Electronic check"))
    churned = (rng.rand(n) < 1 / (1 + np.exp(-z))).astype(int)

    ids = np.arange(100001, 100001 + n)
    customers = pd.DataFrame({
        "customer_id": ids, "region": region, "tenure_months": tenure,
        "contract": contract, "internet_service": internet,
        "support_calls": support, "churned": churned,
    })
    billing = pd.DataFrame({
        "customer_id": ids, "monthly_charges": monthly,
        "total_charges": np.round(monthly * tenure, 2),
        "late_payments": late, "payment_method": payment,
    })

    conn = connect()
    customers.to_sql("customers", conn, if_exists="replace", index=False)
    billing.to_sql("billing", conn, if_exists="replace", index=False)
    conn.close()
    return n


if __name__ == "__main__":
    print("generated %d customers" % generate())
