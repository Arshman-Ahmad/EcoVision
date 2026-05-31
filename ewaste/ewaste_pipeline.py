import joblib
import numpy as np
from pathlib import Path

_MODEL_PATH = Path(__file__).parent / "ewaste_model.pkl"

_DROPOFFS = {
    "Karachi":    "Karachi Recycling Hub, Korangi Industrial Area",
    "Lahore":     "Lahore Waste Management Company, Gulberg",
    "Islamabad":  "CDA E-Waste Collection Point, G-10 Markaz",
    "Faisalabad": "Faisalabad Industrial Estate Recycling Center",
    "Peshawar":   "KPK E-Waste Collection Center, Hayatabad",
}
_DEFAULT_DROPOFF = "Contact your local municipal waste authority for e-waste collection"

_model = None


def _load():
    global _model
    if _model is None:
        _model = joblib.load(_MODEL_PATH)


def analyze_ewaste(
    device_type: str,
    brand_tier: int,
    age_years: float,
    battery_health: int,
    condition_score: int,
    ram_gb: int,
    storage_gb: int,
    repair_history: int,
    original_price_pkr: int,
    city: str,
) -> dict:
    _load()

    le         = _model["label_encoder"]
    clf        = _model["classifier"]
    reg        = _model["regressor"]
    label_map  = _model["label_map"]

    device_enc = le.transform([device_type])[0] if device_type in le.classes_ else 0

    # toxicity_score: derive from device type heuristic (matches dataset logic)
    _toxicity_base = {
        "Mobile Phone": 7.5, "Laptop": 8.0, "Desktop PC": 8.5,
        "Television": 7.0, "Refrigerator": 6.5, "Washing Machine": 5.0,
        "Tablet": 7.0,
    }
    toxicity_score = round(_toxicity_base.get(device_type, 6.0) - condition_score * 0.3 +
                           (age_years / 15) * 1.5, 1)
    toxicity_score = float(np.clip(toxicity_score, 1.0, 10.0))

    features = np.array([[
        device_enc, brand_tier, age_years, battery_health,
        condition_score, ram_gb, storage_gb, repair_history,
        original_price_pkr, toxicity_score,
    ]])

    disposal_class = int(clf.predict(features)[0])
    proba          = clf.predict_proba(features)[0]
    confidence     = round(float(proba[disposal_class]), 4)
    disposal_label = label_map[disposal_class]

    estimated_resale_pkr = int(round(reg.predict(features)[0] / 500) * 500)

    # carbon saved heuristic
    _carbon_base = {
        "Mobile Phone": 70, "Laptop": 150, "Desktop PC": 200,
        "Television": 200, "Refrigerator": 500, "Washing Machine": 400,
        "Tablet": 100,
    }
    carbon_saved_kg = _carbon_base.get(device_type, 100)

    nearest_dropoff = _DROPOFFS.get(city, _DEFAULT_DROPOFF)

    if disposal_label == "Resell":
        resale_part = f"Estimated resale value is PKR {estimated_resale_pkr:,}."
    else:
        resale_part = ""

    if toxicity_score >= 7:
        eco_part = "This device contains hazardous materials — please use a certified e-waste facility."
    else:
        eco_part = f"Proper disposal will save approximately {carbon_saved_kg} kg of CO₂."

    explanation = (
        f"Your {age_years:.0f}-year-old {device_type} has a condition score of "
        f"{condition_score}/5 and a toxicity score of {toxicity_score}/10. "
        f"Based on its age, condition, and market value, our AI recommends {disposal_label}. "
        f"{resale_part} {eco_part}".strip()
    )

    return {
        "disposal_label":       disposal_label,
        "disposal_class":       disposal_class,
        "confidence":           confidence,
        "toxicity_score":       toxicity_score,
        "estimated_resale_pkr": estimated_resale_pkr,
        "carbon_saved_kg":      carbon_saved_kg,
        "nearest_dropoff":      nearest_dropoff,
        "explanation":          explanation,
    }
