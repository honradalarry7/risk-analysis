"""ETL and feature engineering: join CRM + billing and build the model matrix."""
import pandas as pd

from .db import connect

# First level of each categorical is the baseline (dropped) level.
CATS = {
    "contract": ["Month-to-month", "One year", "Two year"],
    "internet_service": ["None", "DSL", "Fiber"],
    "payment_method": ["Bank transfer", "Credit card", "Electronic check", "Mailed check"],
    "region": ["North", "South", "East", "West"],
}
NUMS = ["tenure_months", "support_calls", "monthly_charges", "total_charges", "late_payments"]

QUERY = """
SELECT c.customer_id, c.region, c.tenure_months, c.contract, c.internet_service,
       c.support_calls, c.churned,
       b.monthly_charges, b.total_charges, b.late_payments, b.payment_method
FROM customers c JOIN billing b ON b.customer_id = c.customer_id
"""


def load_frame():
    conn = connect()
    df = pd.read_sql_query(QUERY, conn)
    conn.close()
    return df


def build_features(df):
    """Numeric columns plus fixed one-hot columns, identical for train and score."""
    X = df[NUMS].astype(float).copy()
    X["calls_per_year"] = df["support_calls"] * 12.0 / df["tenure_months"]
    for col, levels in sorted(CATS.items()):
        for level in levels[1:]:
            X["%s=%s" % (col, level)] = (df[col] == level).astype(float)
    return X
