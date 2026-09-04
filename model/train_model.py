"""
train_model.py
---------------
Trains and evaluates ML models to predict e-waste value (INR),
picks the best performer, and saves:
  - model/ewaste_model.pkl      (trained sklearn pipeline)
  - model/feature_importance.json
  - model/metrics.json
"""

import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, mean_absolute_percentage_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

DATA_PATH = "/home/claude/ewaste_project/data/ewaste_dataset.csv"
MODEL_PATH = "/home/claude/ewaste_project/model/ewaste_model.pkl"
METRICS_PATH = "/home/claude/ewaste_project/model/metrics.json"
FI_PATH = "/home/claude/ewaste_project/model/feature_importance.json"

CATEGORICAL = ["category", "brand_tier", "condition"]
NUMERIC = [
    "original_price_inr", "age_years", "weight_kg", "ram_gb",
    "storage_gb", "has_original_box", "has_charger", "screen_damage",
]
TARGET = "estimated_value_inr"


def build_preprocessor():
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ],
        remainder="passthrough",  # numeric cols pass through unchanged
    )


def main():
    df = pd.read_csv(DATA_PATH)
    X = df[CATEGORICAL + NUMERIC]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    candidates = {
        "RandomForest": RandomForestRegressor(
            n_estimators=300, max_depth=14, min_samples_leaf=2,
            random_state=42, n_jobs=-1
        ),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=300, max_depth=4, learning_rate=0.05, random_state=42
        ),
        "Ridge": Ridge(alpha=1.0),
    }

    results = {}
    fitted_pipelines = {}

    for name, estimator in candidates.items():
        pipe = Pipeline(steps=[
            ("preprocess", build_preprocessor()),
            ("model", estimator),
        ])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        preds = np.clip(preds, 0, None)

        mae = mean_absolute_error(y_test, preds)
        r2 = r2_score(y_test, preds)
        mape = mean_absolute_percentage_error(y_test, preds)

        results[name] = {"MAE_inr": round(mae, 2), "R2": round(r2, 4), "MAPE": round(mape, 4)}
        fitted_pipelines[name] = pipe
        print(f"{name:18s} | MAE: Rs.{mae:,.2f} | R2: {r2:.4f} | MAPE: {mape:.2%}")

    best_name = max(results, key=lambda k: results[k]["R2"])
    best_pipe = fitted_pipelines[best_name]
    print(f"\nBest model: {best_name}")

    joblib.dump(best_pipe, MODEL_PATH)

    with open(METRICS_PATH, "w") as f:
        json.dump({"best_model": best_name, "results": results}, f, indent=2)

    # Feature importance (only meaningful for tree models)
    if best_name in ("RandomForest", "GradientBoosting"):
        ohe = best_pipe.named_steps["preprocess"].named_transformers_["cat"]
        cat_feature_names = list(ohe.get_feature_names_out(CATEGORICAL))
        all_feature_names = cat_feature_names + NUMERIC
        importances = best_pipe.named_steps["model"].feature_importances_

        # Aggregate one-hot importances back to their parent categorical column
        agg = {c: 0.0 for c in CATEGORICAL}
        for fname, imp in zip(all_feature_names, importances):
            matched = False
            for c in CATEGORICAL:
                if fname.startswith(c + "_"):
                    agg[c] += float(imp)
                    matched = True
                    break
            if not matched:
                agg[fname] = float(imp)

        agg_sorted = dict(sorted(agg.items(), key=lambda kv: kv[1], reverse=True))
        with open(FI_PATH, "w") as f:
            json.dump(agg_sorted, f, indent=2)
        print("\nFeature importance:")
        for k, v in agg_sorted.items():
            print(f"  {k:20s} {v:.4f}")

    print(f"\nSaved model to {MODEL_PATH}")


if __name__ == "__main__":
    main()
