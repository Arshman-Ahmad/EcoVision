import random
import shutil
from pathlib import Path
from tqdm import tqdm

random.seed(42)

SRC     = Path("D:/EcoVision/dataset_processed")
DST     = Path("D:/EcoVision/dataset_final")
SPLITS  = ["studio", "raw"]
CLASSES = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

TRAIN_RATIO = 0.70
VAL_RATIO   = 0.15
TEST_RATIO  = 0.15

# ── Create output folders ──────────────────────────────────────────────────────
for partition in ["train", "val", "test"]:
    for split in SPLITS:
        for cls in CLASSES:
            (DST / partition / split / cls).mkdir(parents=True, exist_ok=True)

# ── Split and copy ─────────────────────────────────────────────────────────────
summary = {}   # (partition, split, cls) -> count

for split in SPLITS:
    for cls in CLASSES:
        src_dir = SRC / split / cls
        if not src_dir.exists():
            for p in ["train", "val", "test"]:
                summary[(p, split, cls)] = 0
            continue

        files = sorted(f for f in src_dir.iterdir() if f.suffix.lower() in IMG_EXTS)
        random.shuffle(files)

        n = len(files)
        n_train = int(n * TRAIN_RATIO)
        n_val   = int(n * VAL_RATIO)
        # test gets the remainder to ensure no images are lost
        n_test  = n - n_train - n_val

        partitions = {
            "train": files[:n_train],
            "val":   files[n_train:n_train + n_val],
            "test":  files[n_train + n_val:],
        }

        for partition, pfiles in partitions.items():
            dest_dir = DST / partition / split / cls
            for f in tqdm(pfiles, desc=f"{partition}/{split}/{cls}", unit="img", leave=False):
                shutil.copy2(f, dest_dir / f.name)
            summary[(partition, split, cls)] = len(pfiles)

# ── Print summary table ────────────────────────────────────────────────────────
print(f"\n{'='*74}")
print(f"  FINAL DATASET SPLIT SUMMARY")
print(f"{'='*74}")

for split in SPLITS:
    print(f"\n  {split.upper()} split")
    print(f"  {'Class':<14} {'train':>8} {'val':>8} {'test':>8} {'total':>8}")
    print(f"  {'-'*50}")
    split_total = [0, 0, 0, 0]
    for cls in CLASSES:
        tr = summary.get(("train", split, cls), 0)
        va = summary.get(("val",   split, cls), 0)
        te = summary.get(("test",  split, cls), 0)
        tot = tr + va + te
        split_total[0] += tr
        split_total[1] += va
        split_total[2] += te
        split_total[3] += tot
        print(f"  {cls:<14} {tr:>8,} {va:>8,} {te:>8,} {tot:>8,}")
    print(f"  {'-'*50}")
    print(f"  {'TOTAL':<14} {split_total[0]:>8,} {split_total[1]:>8,} {split_total[2]:>8,} {split_total[3]:>8,}")

# ── Grand total ────────────────────────────────────────────────────────────────
print(f"\n{'='*74}")
print(f"  GRAND TOTAL ACROSS ALL SPLITS")
print(f"{'='*74}")
print(f"  {'Partition':<10} {'studio':>10} {'raw':>10} {'total':>10}")
print(f"  {'-'*44}")
grand = 0
for partition in ["train", "val", "test"]:
    s = sum(summary.get((partition, "studio", cls), 0) for cls in CLASSES)
    r = sum(summary.get((partition, "raw",    cls), 0) for cls in CLASSES)
    t = s + r
    grand += t
    print(f"  {partition:<10} {s:>10,} {r:>10,} {t:>10,}")
print(f"  {'-'*44}")
print(f"  {'ALL':<10} {sum(summary.get((p,'studio',c),0) for p in ['train','val','test'] for c in CLASSES):>10,} "
      f"{sum(summary.get((p,'raw',c),0) for p in ['train','val','test'] for c in CLASSES):>10,} "
      f"{grand:>10,}")
print(f"{'='*74}")
print(f"\n  Output saved to: {DST}")
print(f"  Ratios: train 70% / val 15% / test 15%  (stratified per class)\n")
