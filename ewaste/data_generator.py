import pandas as pd
import numpy as np

np.random.seed(42)
N = 10000

# ── CONFIG ────────────────────────────────────────────────────────────────────

CITIES = ["Karachi", "Lahore", "Islamabad", "Faisalabad", "Peshawar"]

DEVICE_TYPES = [
    "Mobile Phone", "Laptop", "Desktop PC",
    "Television", "Refrigerator", "Washing Machine", "Tablet"
]

# Brands realistic for Pakistan market per device type
BRANDS = {
    "Mobile Phone":    ["Samsung", "Oppo", "Vivo", "Xiaomi", "Infinix", "Tecno", "Rivo", "QMobile", "Nokia", "Apple"],
    "Laptop":          ["Dell", "HP", "Lenovo", "Acer", "Asus", "Apple", "Toshiba", "MSI"],
    "Desktop PC":      ["Dell", "HP", "Lenovo", "Local Assembled", "Acer", "Asus"],
    "Television":      ["Samsung", "LG", "Sony", "Haier", "TCL", "Changhong Ruba", "PEL", "Orient"],
    "Refrigerator":    ["Dawlance", "Haier", "PEL", "Samsung", "LG", "Orient", "Waves", "Kenwood"],
    "Washing Machine": ["Dawlance", "Haier", "PEL", "Samsung", "LG", "Super Asia", "Kenwood", "Waves"],
    "Tablet":          ["Samsung", "Apple", "Huawei", "Lenovo", "Xiaomi", "Q-Tab"],
}

# Original price ranges in PKR (min, max)
PRICE_RANGES = {
    "Mobile Phone":    (8_000,   150_000),
    "Laptop":          (40_000,  300_000),
    "Desktop PC":      (35_000,  250_000),
    "Television":      (25_000,  200_000),
    "Refrigerator":    (40_000,  180_000),
    "Washing Machine": (20_000,  120_000),
    "Tablet":          (15_000,  120_000),
}

# Hazardous material base score (0–10) per device
TOXICITY_BASE = {
    "Mobile Phone":    6,
    "Laptop":          5,
    "Desktop PC":      6,
    "Television":      8,   # older CRT-style TVs, high lead
    "Refrigerator":    7,   # refrigerants
    "Washing Machine": 4,
    "Tablet":          5,
}

# CO₂ saved (kg) if recycled, per device type
CARBON_SAVED = {
    "Mobile Phone":    70,
    "Laptop":          300,
    "Desktop PC":      350,
    "Television":      200,
    "Refrigerator":    500,
    "Washing Machine": 250,
    "Tablet":          120,
}

# ── GENERATE BASE COLUMNS ─────────────────────────────────────────────────────

device_type  = np.random.choice(DEVICE_TYPES, N)
city         = np.random.choice(CITIES, N)
brand        = [np.random.choice(BRANDS[d]) for d in device_type]

# Device age: skewed — most devices 1–6 years, some older
age = np.clip(np.random.exponential(scale=3.5, size=N), 0.5, 15).round(1)

# Battery health: degrades with age + noise; non-applicable devices get 0
battery_health = np.where(
    np.isin(device_type, ["Mobile Phone", "Laptop", "Tablet"]),
    np.clip((100 - age * 6 + np.random.normal(0, 8, N)).round(0), 10, 100).astype(int),
    0   # not applicable for TV, fridge, etc.
)

# Physical condition: 1 (broken) to 5 (excellent), inversely correlated with age
condition_raw = 5.5 - (age * 0.25) + np.random.normal(0, 0.8, N)
condition = np.clip(condition_raw.round(0), 1, 5).astype(int)

# RAM (GB) — only meaningful for phones/laptops/desktops/tablets
RAM_MAP = {
    "Mobile Phone": [2, 3, 4, 6, 8, 12],
    "Laptop":       [4, 8, 16, 32],
    "Desktop PC":   [4, 8, 16, 32],
    "Tablet":       [2, 3, 4, 6, 8],
}
ram_gb = [
    np.random.choice(RAM_MAP[d]) if d in RAM_MAP else 0
    for d in device_type
]

# Storage (GB)
STORAGE_MAP = {
    "Mobile Phone": [32, 64, 128, 256],
    "Laptop":       [128, 256, 512, 1000],
    "Desktop PC":   [256, 512, 1000, 2000],
    "Tablet":       [32, 64, 128, 256],
}
storage_gb = [
    np.random.choice(STORAGE_MAP[d]) if d in STORAGE_MAP else 0
    for d in device_type
]

# Screen size (inches)
SCREEN_MAP = {
    "Mobile Phone": (5.0, 6.8),
    "Laptop":       (13.0, 17.0),
    "Desktop PC":   (19.0, 32.0),
    "Television":   (24.0, 75.0),
    "Tablet":       (7.0, 12.0),
}
screen_size = [
    round(np.random.uniform(*SCREEN_MAP[d]), 1) if d in SCREEN_MAP else 0.0
    for d in device_type
]

# Number of repairs
repair_history = np.random.choice([0, 1, 2, 3, 4], N, p=[0.45, 0.30, 0.15, 0.07, 0.03])

# Original purchase price in PKR
original_price = np.array([
    int(np.random.uniform(*PRICE_RANGES[d]) // 500 * 500)
    for d in device_type
])

# Brand tier: 0=Budget, 1=Mid, 2=Premium
BRAND_TIER = {
    "Apple": 2, "Samsung": 2, "Sony": 2, "LG": 2, "Dell": 2, "HP": 1,
    "Lenovo": 1, "Haier": 1, "Dawlance": 1, "PEL": 1, "Oppo": 1,
    "Xiaomi": 1, "Vivo": 1, "Huawei": 1, "TCL": 1, "Orient": 1,
    "Acer": 1, "Asus": 1, "MSI": 2, "Toshiba": 1,
    "Infinix": 0, "Tecno": 0, "Rivo": 0, "QMobile": 0, "Nokia": 0,
    "Super Asia": 0, "Kenwood": 0, "Waves": 0, "Changhong Ruba": 0,
    "Local Assembled": 0, "Q-Tab": 0,
}
brand_tier = [BRAND_TIER.get(b, 1) for b in brand]

# ── COMPUTED COLUMNS ──────────────────────────────────────────────────────────

toxicity_score = np.array([
    min(10, round(TOXICITY_BASE[d] + (age[i] * 0.15) + repair_history[i] * 0.2, 1))
    for i, d in enumerate(device_type)
])

carbon_saved_kg = np.array([CARBON_SAVED[d] for d in device_type])

# ── DISPOSAL CLASS (rule-based, mimics expert logic) ─────────────────────────
# 0 = Recycle  1 = Refurbish  2 = Resell  3 = Safe Dispose

def get_disposal(i):
    d   = device_type[i]
    a   = age[i]
    c   = condition[i]
    b   = battery_health[i]
    rep = repair_history[i]
    tier = brand_tier[i]

    # Very old or very damaged → Recycle or Safe Dispose
    if a >= 10 or c == 1:
        return 3 if toxicity_score[i] >= 7 else 0

    # Good condition, young, premium/mid brand → Resell
    if a <= 3 and c >= 4 and tier >= 1 and rep <= 1:
        if d in ["Mobile Phone", "Laptop", "Tablet"] and b >= 70:
            return 2
        if d in ["Refrigerator", "Washing Machine", "Television", "Desktop PC"]:
            return 2

    # Moderate condition → Refurbish
    if 2 <= c <= 3 and a <= 7 and rep <= 2:
        return 1

    # Decent age, okay condition → could still resell
    if a <= 5 and c >= 3 and tier == 2:
        return 2

    # Old but not ancient → Recycle
    if a >= 7:
        return 0

    # Default → Refurbish
    return 1

disposal_class = np.array([get_disposal(i) for i in range(N)])
disposal_label = np.where(
    disposal_class == 0, "Recycle",
    np.where(disposal_class == 1, "Refurbish",
    np.where(disposal_class == 2, "Resell", "Safe Dispose"))
)

# ── ESTIMATED RESALE PRICE IN PKR ────────────────────────────────────────────
# Depreciates with age and condition; brand tier adds premium

depreciation = np.clip(1 - (age * 0.10) - ((5 - condition) * 0.05), 0.05, 0.95)
tier_multiplier = np.where(
    np.array(brand_tier) == 2, 1.15,
    np.where(np.array(brand_tier) == 1, 1.0, 0.80)
)
battery_factor = np.where(
    np.isin(device_type, ["Mobile Phone", "Laptop", "Tablet"]),
    np.clip(battery_health / 100, 0.5, 1.0),
    1.0
)
estimated_resale_pkr = (
    original_price * depreciation * tier_multiplier * battery_factor
).astype(int) // 500 * 500   # round to nearest 500 PKR

# ── ASSEMBLE DATAFRAME ────────────────────────────────────────────────────────

df = pd.DataFrame({
    "city":                 city,
    "device_type":          device_type,
    "brand":                brand,
    "brand_tier":           brand_tier,          # 0=Budget 1=Mid 2=Premium
    "age_years":            age,
    "battery_health_pct":   battery_health,      # 0 if not applicable
    "condition_score":      condition,            # 1–5
    "ram_gb":               ram_gb,              # 0 if not applicable
    "storage_gb":           storage_gb,          # 0 if not applicable
    "screen_size_inches":   screen_size,         # 0 if not applicable
    "repair_history":       repair_history,
    "original_price_pkr":   original_price,
    "toxicity_score":       toxicity_score,      # 0–10
    "carbon_saved_kg":      carbon_saved_kg,
    "estimated_resale_pkr": estimated_resale_pkr,
    "disposal_class":       disposal_class,      # 0/1/2/3 (for ML model)
    "disposal_label":       disposal_label,      # human-readable
})

# ── SAVE ──────────────────────────────────────────────────────────────────────

output_path = "/home/claude/ewaste_pakistan_dataset.csv"
df.to_csv(output_path, index=False)
print(f"Dataset saved → {output_path}")
print(f"Shape: {df.shape}")
print(f"\nDisposal class distribution:")
print(df["disposal_label"].value_counts())
print(f"\nDevice type distribution:")
print(df["device_type"].value_counts())
print(f"\nCity distribution:")
print(df["city"].value_counts())
print(f"\nSample rows:")
print(df.head(3).to_string())
