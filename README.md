# WasteWise — E-Waste Valuation Predictor

A machine learning web app that estimates the monetary value of an
electronic device (laptop, phone, TV, etc.) based on its age, condition,
specs, and weight — combining **resale economics** with **scrap-material
recovery economics**. Built as a B.E. CSE mini-project.

\---

## 1\. What this project does

You enter a device's category, brand tier, condition, original price, age,
weight, and a few specs. A trained **Random Forest Regression** model
predicts what the device is worth today, in INR, along with a confidence
range — instantly, in a browser.

**Why it's not just a toy demo:** the underlying logic mirrors how e-waste
is actually valued in the real world:

* A **working** device is worth a depreciated fraction of its original price.
* A **dead/unrepairable** device is still worth something — its recoverable
copper, aluminium, steel, and trace PCB gold, scaled by weight.
* The model learns the blend between these two automatically from data,
rather than us hard-coding a formula.

\---

## 2\. Project structure

```
ewaste\\\_project/
├── app.py                      # Flask server (routes + prediction API)
├── requirements.txt
├── data/
│   ├── generate\\\_dataset.py     # Builds the synthetic training dataset
│   └── ewaste\\\_dataset.csv      # 6,000 generated records
├── model/
│   ├── train\\\_model.py          # Trains \\\& compares 3 regression models
│   ├── ewaste\\\_model.pkl        # Saved best model (RandomForest pipeline)
│   ├── metrics.json            # R², MAE, MAPE for each candidate model
│   └── feature\\\_importance.json
├── templates/
│   └── index.html              # UI: calculator + methodology + model stats
└── static/
    ├── css/style.css
    └── js/script.js
```

\---

## 3\. How to run it

```bash
# 1. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\\\\Scripts\\\\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) regenerate data \\\& retrain — a trained model is already included
python3 data/generate\\\_dataset.py
python3 model/train\\\_model.py

# 4. Run the web app
python3 app.py
```

Open **http://127.0.0.1:5000** in your browser. That's it.

> Tip for expo day: run this on your laptop beforehand, keep the server
> running, and just have the browser tab open — no internet connection
> is required once the page has loaded and fonts are cached.

\---

## 4\. The dataset

Real bulk e-waste pricing data isn't publicly available, so a **synthetic,
economically-grounded simulator** (`data/generate\\\_dataset.py`) generates
6,000 realistic records across 10 device categories (Laptop, Desktop PC,
Mobile Phone, LED Monitor, Tablet, Printer, Smart TV, Keyboard,
Refrigerator, Washing Machine).

Each record's value is computed from two components, plus market noise:

|Component|Logic|
|-|-|
|**Resale value**|`original\\\_price × depreciation(age, category life) × condition\\\_factor × spec\\\_bonus × accessory\\\_bonus`|
|**Scrap value**|`weight\\\_kg × category\\\_scrap\\\_rate` (approximates recoverable copper/aluminium/steel/PCB-gold value)|
|**Final value**|`max(resale\\\_value, 0.9 × scrap\\\_value)`, then ±12% market noise|

This is explainable in your viva/demo: *"we didn't have access to a real
market dataset, so we modelled the two economic mechanisms that actually
drive e-waste pricing, generated synthetic data from them, and trained a
model that learns the resulting non-linear pattern — the same approach
you'd use to bootstrap a pricing model before real transaction data is
available."*

**To make this production-real**, swap `ewaste\\\_dataset.csv` for scraped
listings (OLX/Cashify/Quikr) or scrap-dealer purchase records — the model
training code doesn't need to change, only the CSV.

\---

## 5\. The model

`model/train\\\_model.py` trains and compares three regressors:

|Model|R²|MAE (₹)|
|-|-|-|
|**Random Forest** (selected)|**0.96**|**\~₹660**|
|Gradient Boosting|0.95|\~₹830|
|Ridge Regression (linear baseline)|0.50|\~₹3,130|

The large gap over the linear baseline is the key talking point: **device
value is a non-linear function of age and condition** (a 6-year-old laptop
isn't worth 6× less than a 1-year-old one — depreciation curves bend), which
only the tree-based ensemble models capture well.

Feature importance shows **age, original price, and condition** dominate
the prediction — matching real-world intuition, which is good evidence
the model learned something sensible rather than noise.

\---

## 6\. API

`POST /api/predict` — JSON body:

```json
{
  "category": "Laptop",
  "brand\\\_tier": "Mid-range",
  "condition": "Working",
  "original\\\_price\\\_inr": 50000,
  "age\\\_years": 3,
  "weight\\\_kg": 1.8,
  "ram\\\_gb": 8,
  "storage\\\_gb": 256,
  "has\\\_original\\\_box": false,
  "has\\\_charger": true,
  "screen\\\_damage": false
}
```

Response:

```json
{
  "estimated\\\_value\\\_inr": 8856.24,
  "range\\\_low\\\_inr": 4011.46,
  "range\\\_high\\\_inr": 15037.32
}
```

\---

## 7\. Ideas for extending it (good "future scope" slide material)

* Replace synthetic data with scraped real listings for ground-truth accuracy.
* Add image upload + a CNN condition classifier (detect screen cracks,
dents) instead of a manual "condition" dropdown.
* Add a **carbon/e-waste impact estimate** alongside the price (kg of CO₂
saved by refurbishing vs. discarding).
* Deploy publicly (Render/Railway) with a shareable link and QR code for
expo visitors to try it on their own phones.
* Add a "bulk upload CSV" mode for recyclers valuing many devices at once.

\---

## 8\. Suggested 2-minute expo pitch

1. **Problem** — millions of devices are discarded without knowing their
real value; people either scrap something with resale worth, or expect
too much for something that's basically e-waste.
2. **Approach** — show the live calculator, run 2 contrasting examples:
a near-new laptop (high resale value) and a dead phone (near-zero,
floored by scrap material value).
3. **How it works** — one sentence on the resale-vs-scrap blend, point to
the model performance stats (R² 0.96) and feature importance chart.
4. **Close** — mention the future scope (real data, image-based condition
detection, carbon impact).


