"""Flask REST API and static dashboard for the churn scores."""
import json
import os

from flask import Flask, jsonify, request

from churn.db import MODEL_DIR, connect

app = Flask(__name__, static_folder="static", static_url_path="")

JOINED = """
FROM scores s
JOIN customers c ON c.customer_id = s.customer_id
JOIN billing b ON b.customer_id = s.customer_id
"""


def query(sql, args=()):
    conn = connect(rows=True)
    try:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def retention_action(row):
    """Simple rule-based next best action for the retention team."""
    if row["risk_band"] == "low":
        return "No action"
    if row["late_payments"] >= 2:
        return "Payment plan outreach"
    if row["support_calls"] >= 3:
        return "Priority support callback"
    if row["contract"] == "Month-to-month":
        return "Offer 12-month contract discount"
    return "Loyalty email"


@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/api/summary")
def summary():
    totals = query("SELECT COUNT(*) AS customers, AVG(c.churned) AS churn_rate, "
                   "AVG(s.churn_probability) AS avg_probability " + JOINED)[0]
    bands = query("SELECT s.risk_band AS band, COUNT(*) AS customers, "
                  "ROUND(SUM(b.monthly_charges), 2) AS monthly_revenue "
                  + JOINED + " GROUP BY s.risk_band")
    contracts = query("SELECT c.contract, COUNT(*) AS customers, AVG(c.churned) AS churn_rate, "
                      "AVG(s.churn_probability) AS avg_probability "
                      + JOINED + " GROUP BY c.contract ORDER BY avg_probability DESC")
    return jsonify(totals=totals, bands=bands, contracts=contracts)


@app.route("/api/customers")
def customers():
    band = request.args.get("band", "")
    page = max(request.args.get("page", 1, type=int), 1)
    size = min(max(request.args.get("size", 20, type=int), 1), 100)
    where, args = "", []
    if band in ("high", "medium", "low"):
        where, args = " WHERE s.risk_band = ?", [band]
    total = query("SELECT COUNT(*) AS n " + JOINED + where, args)[0]["n"]
    rows = query(
        "SELECT s.customer_id, s.churn_probability, s.risk_band, c.region, c.contract, "
        "c.tenure_months, c.support_calls, b.monthly_charges, b.late_payments "
        + JOINED + where + " ORDER BY s.churn_probability DESC LIMIT ? OFFSET ?",
        args + [size, (page - 1) * size])
    for row in rows:
        row["action"] = retention_action(row)
    return jsonify(total=total, page=page, size=size, items=rows)


@app.route("/api/models")
def models():
    with open(os.path.join(MODEL_DIR, "metrics.json")) as fh:
        return jsonify(json.load(fh))


if __name__ == "__main__":
    app.run(debug=False, port=int(os.environ.get("PORT", 5080)))
