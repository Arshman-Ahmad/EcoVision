import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

CSV_PATH   = "d:/EcoVision/ewaste/ewaste_pakistan_dataset.csv"
MODEL_PATH = "d:/EcoVision/ewaste/ewaste_model.pkl"

FEATURES = [
    "device_type", "brand_tier", "age_years", "battery_health_pct",
    "condition_score", "ram_gb", "storage_gb", "repair_history",
    "original_price_pkr", "toxicity_score",
]

df = pd.read_csv(CSV_PATH)
print(f"Loaded {len(df)} rows")

le = LabelEncoder()
df["device_type_enc"] = le.fit_transform(df["device_type"])

feature_cols = [
    "device_type_enc", "brand_tier", "age_years", "battery_health_pct",
    "condition_score", "ram_gb", "storage_gb", "repair_history",
    "original_price_pkr", "toxicity_score",
]

X = df[feature_cols].values
y_class  = df["disposal_class"].values
y_resale = df["estimated_resale_pkr"].values

X_train, X_test, yc_train, yc_test, yr_train, yr_test = train_test_split(
    X, y_class, y_resale, test_size=0.2, random_state=42, stratify=y_class
)

print("Training classifier …")
clf = RandomForestClassifier(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
clf.fit(X_train, yc_train)

print("Training regressor …")
reg = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
reg.fit(X_train, yr_train)

yc_pred = clf.predict(X_test)
acc = accuracy_score(yc_test, yc_pred)
print(f"\nClassifier accuracy: {acc:.4f}")
print(classification_report(yc_test, yc_pred,
      target_names=["Recycle", "Refurbish", "Resell", "Safe Dispose"]))

yr_pred  = reg.predict(X_test)
mae      = np.mean(np.abs(yr_test - yr_pred))
print(f"Regressor MAE (resale PKR): {mae:,.0f}")

label_map = {int(v): df[df["disposal_class"] == v]["disposal_label"].iloc[0]
             for v in df["disposal_class"].unique()}

joblib.dump({
    "classifier":  clf,
    "regressor":   reg,
    "label_encoder": le,
    "feature_cols":  feature_cols,
    "label_map":     label_map,
}, MODEL_PATH)
print(f"\nModel saved → {MODEL_PATH}")
print("Label map:", label_map)
