"""
generate_dataset.py
--------------------
Generates a synthetic but economically-grounded e-waste valuation dataset.

Why synthetic data?
Real e-waste resale/scrap price datasets are not publicly available in bulk,
so we build a rule-based simulator informed by two real phenomena and layer
realistic noise + market randomness on top, so a model trained on it learns
genuine patterns (not just memorizes a formula):

1. RESALE ECONOMICS (for working/repairable devices):
   value = original_price * category_depreciation_curve(age) * condition_factor
           * brand_tier_factor + noise

2. SCRAP / MATERIAL-RECOVERY ECONOMICS (dominant when device is dead/e-waste):
   Devices contain recoverable copper, aluminium, steel, plastic and trace
   gold/silver in PCBs. Value scales with weight and category-specific
   material composition, using approximate market rates (INR/kg).

Final predicted value = max(resale_component, scrap_floor) with blending,
which mirrors reality: a dead phone is still worth ~its PCB gold content
even though resale value is zero.
"""

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
N_SAMPLES = 6000

CATEGORIES = [
    "Laptop", "Desktop PC", "Mobile Phone", "LED Monitor",
    "Tablet", "Printer", "Smart TV", "Keyboard", "Refrigerator", "Washing Machine",
]

BRAND_TIERS = ["Budget", "Mid-range", "Premium"]

CONDITIONS = ["Like New", "Working", "Minor Fault", "Major Fault", "Dead / Scrap Only"]

# --- Category-level base parameters -----------------------------------
# original_price_range (INR), avg_weight_kg, useful_life_years,
# scrap_value_per_kg (INR, blended metal/plastic/PCB recovery rate)
CATEGORY_PARAMS = {
    "Laptop":          {"price": (25000, 150000), "weight": (1.2, 2.5), "life": 6,  "scrap_rate": 55},
    "Desktop PC":      {"price": (20000, 120000), "weight": (5.0, 9.0), "life": 7,  "scrap_rate": 35},
    "Mobile Phone":    {"price": (8000, 120000),  "weight": (0.14, 0.25), "life": 4, "scrap_rate": 180},
    "LED Monitor":     {"price": (6000, 35000),   "weight": (2.5, 5.5), "life": 7,  "scrap_rate": 28},
    "Tablet":          {"price": (10000, 70000),  "weight": (0.35, 0.65), "life": 5, "scrap_rate": 120},
    "Printer":         {"price": (4000, 25000),   "weight": (3.0, 8.0), "life": 6,  "scrap_rate": 22},
    "Smart TV":        {"price": (15000, 90000),  "weight": (5.0, 15.0), "life": 8, "scrap_rate": 30},
    "Keyboard":        {"price": (500, 6000),     "weight": (0.4, 0.9), "life": 6,  "scrap_rate": 18},
    "Refrigerator":    {"price": (18000, 60000),  "weight": (35.0, 65.0), "life": 12, "scrap_rate": 25},
    "Washing Machine": {"price": (15000, 55000),  "weight": (30.0, 55.0), "life": 11, "scrap_rate": 24},
}

BRAND_FACTOR = {"Budget": 0.85, "Mid-range": 1.0, "Premium": 1.2}

CONDITION_FACTOR = {
    "Like New": 0.85,
    "Working": 0.65,
    "Minor Fault": 0.40,
    "Major Fault": 0.18,
    "Dead / Scrap Only": 0.0,
}

CONDITION_WEIGHTS = [0.12, 0.33, 0.25, 0.18, 0.12]  # realistic distribution


def depreciation_curve(age_years, life_years):
    """Exponential depreciation, floors out near end of useful life."""
    rate = 3.2 / life_years  # tuned so value approaches ~5-10% near end of life
    factor = np.exp(-rate * age_years)
    return np.clip(factor, 0.03, 1.0)


def simulate_row():
    category = RNG.choice(CATEGORIES)
    params = CATEGORY_PARAMS[category]

    brand_tier = RNG.choice(BRAND_TIERS, p=[0.4, 0.4, 0.2])
    condition = RNG.choice(CONDITIONS, p=CONDITION_WEIGHTS)

    original_price = RNG.uniform(*params["price"]) * BRAND_FACTOR[brand_tier]
    weight_kg = RNG.uniform(*params["weight"])
    age_years = round(RNG.uniform(0.2, params["life"] * 1.3), 1)

    # RAM/storage only meaningful for compute devices; else 0
    if category in ("Laptop", "Desktop PC", "Tablet", "Mobile Phone"):
        ram_gb = int(RNG.choice([2, 4, 6, 8, 12, 16, 32]))
        storage_gb = int(RNG.choice([32, 64, 128, 256, 512, 1024]))
    else:
        ram_gb = 0
        storage_gb = 0

    has_original_box = RNG.choice([0, 1], p=[0.6, 0.4])
    has_charger = RNG.choice([0, 1], p=[0.15, 0.85])
    screen_damage = 1 if condition in ("Major Fault", "Dead / Scrap Only") and RNG.random() < 0.5 else 0

    # ---- Resale component ----
    dep = depreciation_curve(age_years, params["life"])
    spec_bonus = 1.0
    if ram_gb:
        spec_bonus += (ram_gb / 32) * 0.15 + (storage_gb / 1024) * 0.10
    accessory_bonus = 1.0 + 0.05 * has_original_box + 0.05 * has_charger
    damage_penalty = 0.5 if screen_damage else 1.0

    resale_value = (
        original_price
        * dep
        * CONDITION_FACTOR[condition]
        * spec_bonus
        * accessory_bonus
        * damage_penalty
    )

    # ---- Scrap / material-recovery component ----
    scrap_value = weight_kg * params["scrap_rate"]

    # Blend: resale dominates for working devices, scrap floor kicks in for dead ones
    predicted_value = max(resale_value, scrap_value * 0.9)

    # Market noise (+/- ~12%) to mimic real-world price variance
    noise = RNG.normal(1.0, 0.12)
    predicted_value = max(predicted_value * noise, scrap_value * 0.5)
    predicted_value = round(predicted_value, 2)

    return {
        "category": category,
        "brand_tier": brand_tier,
        "original_price_inr": round(original_price, 2),
        "age_years": age_years,
        "condition": condition,
        "weight_kg": round(weight_kg, 2),
        "ram_gb": ram_gb,
        "storage_gb": storage_gb,
        "has_original_box": has_original_box,
        "has_charger": has_charger,
        "screen_damage": screen_damage,
        "estimated_value_inr": predicted_value,
    }


def main():
    rows = [simulate_row() for _ in range(N_SAMPLES)]
    df = pd.DataFrame(rows)
    out_path = "/home/claude/ewaste_project/data/ewaste_dataset.csv"
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df)} rows to {out_path}")
    print(df.head(8).to_string())
    print("\nSummary stats (estimated_value_inr):")
    print(df["estimated_value_inr"].describe())


if __name__ == "__main__":
    main()
