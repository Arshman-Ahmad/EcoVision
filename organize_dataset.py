import os
import shutil
from pathlib import Path
from tqdm import tqdm

BASE = Path("D:/EcoVision")
DOWNLOADS = BASE / "downloads"
DATASET = BASE / "dataset"

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# ── TACO class index → our class ──────────────────────────────────────────────
TACO_MAP = {
    0: "metal",    # Aluminium foil
    1: "metal",    # Bottle cap
    2: "plastic",  # Bottle
    3: "glass",    # Broken glass
    4: "metal",    # Can
    5: "cardboard",# Carton
    6: "trash",    # Cigarette
    7: "trash",    # Cup (ambiguous)
    8: "metal",    # Lid
    9: "trash",    # Other litter
    10: "plastic", # Other plastic
    11: "paper",   # Paper
    12: "plastic", # Plastic bag - wrapper
    13: "plastic", # Plastic container
    14: "metal",   # Pop tab
    15: "plastic", # Straw
    16: "plastic", # Styrofoam piece
    17: "trash",   # Unlabeled litter
}

# ── Recyclable & Household category → our class ───────────────────────────────
RECYCLABLE_MAP = {
    "aerosol_cans": "metal",
    "aluminum_food_cans": "metal",
    "aluminum_soda_cans": "metal",
    "cardboard_boxes": "cardboard",
    "cardboard_packaging": "cardboard",
    "clothing": "trash",
    "coffee_grounds": "organic",
    "disposable_plastic_cutlery": "plastic",
    "eggshells": "organic",
    "food_waste": "organic",
    "glass_beverage_bottles": "glass",
    "glass_cosmetic_containers": "glass",
    "glass_food_jars": "glass",
    "magazines": "paper",
    "newspaper": "paper",
    "office_paper": "paper",
    "paper_cups": "paper",
    "plastic_cup_lids": "plastic",
    "plastic_detergent_bottles": "plastic",
    "plastic_food_containers": "plastic",
    "plastic_shopping_bags": "plastic",
    "plastic_soda_bottles": "plastic",
    "plastic_straws": "plastic",
    "plastic_trash_bags": "trash",
    "plastic_water_bottles": "plastic",
    "shoes": "trash",
    "steel_food_cans": "metal",
    "styrofoam_cups": "plastic",
    "styrofoam_food_containers": "plastic",
    "tea_bags": "organic",
}

copied = 0
skipped = 0


def safe_copy(src: Path, dest_dir: Path, prefix: str = ""):
    global copied, skipped
    if src.suffix.lower() not in IMG_EXTS:
        return
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = (prefix + src.name) if prefix else src.name
    dest = dest_dir / name
    # avoid collisions
    counter = 1
    while dest.exists():
        dest = dest_dir / f"{src.stem}_{counter}{src.suffix}"
        counter += 1
    shutil.copy2(src, dest)
    copied += 1


# ── 1. Techsash Waste Classification ──────────────────────────────────────────
# O = organic → studio/organic
# R = recyclable, no filename hints → studio/trash (can't sub-classify)
print("\n[1/5] Techsash: O->studio/organic, R->studio/trash")
for split_dir in ["TRAIN", "TEST"]:
    for label, cls in [("O", "organic"), ("R", "trash")]:
        src_dir = DOWNLOADS / "techsash" / "DATASET" / split_dir / label
        dest_dir = DATASET / "studio" / cls
        if not src_dir.exists():
            # try nested DATASET/DATASET path
            src_dir = DOWNLOADS / "techsash" / "DATASET" / "DATASET" / split_dir / label
        if src_dir.exists():
            files = [f for f in src_dir.iterdir() if f.is_file()]
            for f in tqdm(files, desc=f"techsash {split_dir}/{label}"):
                safe_copy(f, dest_dir, prefix=f"techsash_{split_dir}_")
        else:
            print(f"  WARNING: not found: {src_dir}")


# ── 2. Garbage Classification ─────────────────────────────────────────────────
# cardboard, glass, metal, paper, plastic, trash → studio/{class}
print("\n[2/5] Garbage Classification → studio/")
gc_root = DOWNLOADS / "garbage" / "Garbage classification" / "Garbage classification"
for cls_dir in gc_root.iterdir() if gc_root.exists() else []:
    if cls_dir.is_dir():
        cls = cls_dir.name.lower()
        if cls in {"cardboard", "glass", "metal", "paper", "plastic", "trash"}:
            dest_dir = DATASET / "studio" / cls
            files = [f for f in cls_dir.iterdir() if f.is_file()]
            for f in tqdm(files, desc=f"garbage/{cls}"):
                safe_copy(f, dest_dir, prefix="gc_")


# ── 3. Recyclable & Household Waste ──────────────────────────────────────────
# default/ subfolder → studio/{class}
# real_world/ subfolder → raw/{class}
print("\n[3/5] Recyclable & Household -> studio/ (default) and raw/ (real_world)")
recyclable_root = DOWNLOADS / "recyclable" / "images" / "images"
for cat_dir in sorted(recyclable_root.iterdir()) if recyclable_root.exists() else []:
    if not cat_dir.is_dir():
        continue
    cls = RECYCLABLE_MAP.get(cat_dir.name)
    if cls is None:
        print(f"  SKIP unmapped category: {cat_dir.name}")
        continue
    for sub in ["default", "real_world"]:
        sub_dir = cat_dir / sub
        split = "studio" if sub == "default" else "raw"
        dest_dir = DATASET / split / cls
        if sub_dir.exists():
            files = [f for f in sub_dir.iterdir() if f.is_file()]
            for f in tqdm(files, desc=f"recyclable/{cat_dir.name}/{sub}"):
                safe_copy(f, dest_dir, prefix=f"rh_{cat_dir.name}_")


# ── 4. TACO YOLO ──────────────────────────────────────────────────────────────
# Read each label file, pick dominant class, copy image to raw/{class}
print("\n[4/5] TACO YOLO → raw/ (class from label files)")
taco_root = DOWNLOADS / "taco"
for split in ["train", "valid", "test"]:
    img_dir = taco_root / split / "images"
    lbl_dir = taco_root / split / "labels"
    if not img_dir.exists():
        continue
    img_files = [f for f in img_dir.iterdir() if f.is_file() and f.suffix.lower() in IMG_EXTS]
    for img_path in tqdm(img_files, desc=f"taco/{split}"):
        lbl_path = lbl_dir / (img_path.stem + ".txt")
        cls = "trash"  # default
        if lbl_path.exists():
            class_counts: dict[int, int] = {}
            for line in lbl_path.read_text().splitlines():
                parts = line.strip().split()
                if parts:
                    try:
                        c = int(parts[0])
                        class_counts[c] = class_counts.get(c, 0) + 1
                    except ValueError:
                        pass
            if class_counts:
                dominant = max(class_counts, key=class_counts.__getitem__)
                cls = TACO_MAP.get(dominant, "trash")
        safe_copy(img_path, DATASET / "raw" / cls, prefix=f"taco_{split}_")


# ── 5. Raw Trash (single-class, all → raw/trash) ─────────────────────────────
print("\n[5/5] Raw Trash (all images) → raw/trash")
rawtrash_root = DOWNLOADS / "rawtrash"
for split in ["train", "valid", "test"]:
    img_dir = rawtrash_root / split / "images"
    if img_dir.exists():
        files = [f for f in img_dir.iterdir() if f.is_file()]
        for f in tqdm(files, desc=f"rawtrash/{split}"):
            safe_copy(f, DATASET / "raw" / "trash", prefix=f"rawtrash_{split}_")


print(f"\nDone. Copied: {copied}  |  Skipped (non-image): {skipped}")
