from pathlib import Path

DST = Path("D:/EcoVision/dataset_processed")
SPLITS = ["studio", "raw"]
CLASSES = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

counts = {}  # (split, cls) -> int

for split in SPLITS:
    for cls in CLASSES:
        folder = DST / split / cls
        n = sum(1 for f in folder.iterdir() if f.suffix.lower() in IMG_EXTS) if folder.exists() else 0
        counts[(split, cls)] = n

# ── Per-split tables ───────────────────────────────────────────────────────────
for split in SPLITS:
    split_counts = {cls: counts[(split, cls)] for cls in CLASSES}
    max_n = max(split_counts.values())
    min_cls = min(split_counts, key=split_counts.__getitem__)
    min_n = split_counts[min_cls]

    print(f"\n{'='*62}")
    print(f"  {split.upper()} split")
    print(f"{'='*62}")
    print(f"  {'Class':<14} {'Count':>8}   {'vs ideal':>10}   {'need':>8}")
    print(f"  {'-'*52}")
    for cls in CLASSES:
        n = split_counts[cls]
        diff = max_n - n
        bar = "#" * int(n / max_n * 20)
        print(f"  {cls:<14} {n:>8,}   [{bar:<20}]  +{diff:>6,}")
    print(f"  {'-'*52}")
    print(f"  Ideal count / class : {max_n:,}  (match largest class)")
    print(f"  Minority class      : {min_cls}  ({min_n:,} images)")
    print(f"  Augmentation needed : +{max_n - min_n:,} images for {min_cls}")

# ── Combined totals ────────────────────────────────────────────────────────────
print(f"\n{'='*62}")
print(f"  COMBINED (studio + raw)")
print(f"{'='*62}")
print(f"  {'Class':<14} {'studio':>8} {'raw':>8} {'total':>8}   {'bar':<20}")
combined = {}
for cls in CLASSES:
    s = counts[("studio", cls)]
    r = counts[("raw", cls)]
    combined[cls] = s + r

max_combined = max(combined.values())
for cls in CLASSES:
    s = counts[("studio", cls)]
    r = counts[("raw", cls)]
    t = combined[cls]
    bar = "#" * int(t / max_combined * 20)
    print(f"  {cls:<14} {s:>8,} {r:>8,} {t:>8,}   [{bar:<20}]")

min_cls_c = min(combined, key=combined.__getitem__)
max_cls_c = max(combined, key=combined.__getitem__)
print(f"\n  Largest class  : {max_cls_c} ({combined[max_cls_c]:,})")
print(f"  Smallest class : {min_cls_c} ({combined[min_cls_c]:,})")
print(f"  Imbalance ratio: {combined[max_cls_c] / combined[min_cls_c]:.1f}x")
print(f"{'='*62}")
