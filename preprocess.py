import os
import sys
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from tqdm import tqdm

SRC = Path("D:/EcoVision/dataset")
DST = Path("D:/EcoVision/dataset_processed")
SIZE = (224, 224)
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif", ".tiff"}
SPLITS = ["studio", "raw"]
CLASSES = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]

total_processed = 0
total_removed = 0
summary = {}   # (split, cls) -> count

for split in SPLITS:
    for cls in CLASSES:
        src_dir = SRC / split / cls
        dst_dir = DST / split / cls
        dst_dir.mkdir(parents=True, exist_ok=True)

        if not src_dir.exists():
            summary[(split, cls)] = 0
            continue

        files = [f for f in src_dir.iterdir() if f.suffix.lower() in IMG_EXTS]
        processed = 0
        removed = 0
        index = 1

        for f in tqdm(files, desc=f"{split}/{cls}", unit="img"):
            try:
                with Image.open(f) as img:
                    img.verify()          # catch truncated/corrupt files
            except (UnidentifiedImageError, Exception):
                removed += 1
                total_removed += 1
                continue

            try:
                with Image.open(f) as img:
                    img = img.convert("RGB")
                    img = img.resize(SIZE, Image.LANCZOS)
                    out_name = f"{split}_{cls}_{index:05d}.jpg"
                    img.save(dst_dir / out_name, "JPEG", quality=95)
                    index += 1
                    processed += 1
                    total_processed += 1
            except Exception as e:
                removed += 1
                total_removed += 1

        summary[(split, cls)] = processed

# ── Print summary table ────────────────────────────────────────────────────────
print("\n" + "=" * 58)
print(f"{'Class':<14} {'studio':>10} {'raw':>10} {'total':>10}")
print("=" * 58)
for cls in CLASSES:
    s = summary.get(("studio", cls), 0)
    r = summary.get(("raw", cls), 0)
    print(f"{cls:<14} {s:>10,} {r:>10,} {s+r:>10,}")
print("-" * 58)
s_tot = sum(summary.get(("studio", c), 0) for c in CLASSES)
r_tot = sum(summary.get(("raw", c), 0) for c in CLASSES)
print(f"{'TOTAL':<14} {s_tot:>10,} {r_tot:>10,} {s_tot+r_tot:>10,}")
print("=" * 58)
print(f"\nProcessed : {total_processed:,}")
print(f"Removed   : {total_removed:,}  (corrupt / unreadable)")
