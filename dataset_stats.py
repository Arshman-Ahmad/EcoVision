from pathlib import Path

DATASET = Path("D:/EcoVision/dataset")
CLASSES = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

totals = {"studio": {}, "raw": {}}

for split in ["studio", "raw"]:
    for cls in CLASSES:
        folder = DATASET / split / cls
        count = sum(1 for f in folder.iterdir() if f.suffix.lower() in IMG_EXTS) if folder.exists() else 0
        totals[split][cls] = count

col_w = 12

print("\n" + "=" * 55)
print(f"{'Class':<14} {'studio':>10} {'raw':>10} {'total':>10}")
print("=" * 55)

grand_total = 0
for cls in CLASSES:
    s = totals["studio"].get(cls, 0)
    r = totals["raw"].get(cls, 0)
    t = s + r
    grand_total += t
    print(f"{cls:<14} {s:>10,} {r:>10,} {t:>10,}")

print("-" * 55)
s_tot = sum(totals["studio"].values())
r_tot = sum(totals["raw"].values())
print(f"{'TOTAL':<14} {s_tot:>10,} {r_tot:>10,} {grand_total:>10,}")
print("=" * 55)

smallest_cls = min(CLASSES, key=lambda c: totals["studio"].get(c, 0) + totals["raw"].get(c, 0))
smallest_n = totals["studio"].get(smallest_cls, 0) + totals["raw"].get(smallest_cls, 0)
print(f"\nSmallest class: {smallest_cls} ({smallest_n:,} images)")
