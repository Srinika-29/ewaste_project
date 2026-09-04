"""
app.py
------
Flask web app for the E-Waste Valuation Predictor.
Serves the UI and a JSON prediction endpoint backed by the trained
scikit-learn pipeline (model/ewaste_model.pkl).
"""

import json
import os

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "ewaste_model.pkl")
METRICS_PATH = os.path.join(BASE_DIR, "model", "metrics.json")
FI_PATH = os.path.join(BASE_DIR, "model", "feature_importance.json")

app = Flask(__name__)

model = joblib.load(MODEL_PATH)

with open(METRICS_PATH) as f:
    metrics = json.load(f)

with open(FI_PATH) as f:
    feature_importance = json.load(f)

CATEGORIES = [
    "Laptop", "Desktop PC", "Mobile Phone", "LED Monitor",
    "Tablet", "Printer", "Smart TV", "Keyboard", "Refrigerator", "Washing Machine",
]
BRAND_TIERS = ["Budget", "Mid-range", "Premium"]
CONDITIONS = ["Like New", "Working", "Minor Fault", "Major Fault", "Dead / Scrap Only"]

COMPUTE_CATEGORIES = {"Laptop", "Desktop PC", "Tablet", "Mobile Phone"}


@app.route("/")
def index():
    return render_template(
        "index.html",
        categories=CATEGORIES,
        brand_tiers=BRAND_TIERS,
        conditions=CONDITIONS,
        metrics=metrics,
        feature_importance=feature_importance,
    )


@app.route("/api/predict", methods=["POST"])
def predict():
    payload = request.get_json(force=True)

    try:
        category = payload["category"]
        brand_tier = payload["brand_tier"]
        condition = payload["condition"]
        original_price = float(payload["original_price_inr"])
        age_years = float(payload["age_years"])
        weight_kg = float(payload["weight_kg"])
        ram_gb = int(payload.get("ram_gb") or 0)
        storage_gb = int(payload.get("storage_gb") or 0)
        has_original_box = int(bool(payload.get("has_original_box")))
        has_charger = int(bool(payload.get("has_charger")))
        screen_damage = int(bool(payload.get("screen_damage")))
    except (KeyError, TypeError, ValueError) as exc:
        return jsonify({"error": f"Invalid input: {exc}"}), 400

    row = pd.DataFrame([{
        "category": category,
        "brand_tier": brand_tier,
        "condition": condition,
        "original_price_inr": original_price,
        "age_years": age_years,
        "weight_kg": weight_kg,
        "ram_gb": ram_gb,
        "storage_gb": storage_gb,
        "has_original_box": has_original_box,
        "has_charger": has_charger,
        "screen_damage": screen_damage,
    }])

    pred = float(model.predict(row)[0])
    pred = max(pred, 0.0)

    # Confidence band using the trained model's tree spread (RandomForest only)
    low, high = pred * 0.82, pred * 1.18
    try:
        tree_preds = [t.predict(
            model.named_steps["preprocess"].transform(row)
        )[0] for t in model.named_steps["model"].estimators_]
        low, high = min(tree_preds), max(tree_preds)
    except Exception:
        pass

    return jsonify({
        "estimated_value_inr": round(pred, 2),
        "range_low_inr": round(max(low, 0), 2),
        "range_high_inr": round(high, 2),
    })


@app.route("/api/metrics")
def get_metrics():
    return jsonify({"metrics": metrics, "feature_importance": feature_importance})


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
