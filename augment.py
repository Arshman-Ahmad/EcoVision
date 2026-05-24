import random
import math
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps
from tqdm import tqdm

random.seed(42)

DST   = Path("D:/EcoVision/dataset_processed")
SPLITS  = ["studio", "raw"]
CLASSES = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SIZE = (224, 224)

# ── Augmentation ops ───────────────────────────────────────────────────────────
def h_flip(img):
    return ImageOps.mirror(img)

def v_flip(img):
    return ImageOps.flip(img)

def rotate(img):
    angle = random.uniform(-30, 30)
    return img.rotate(angle, expand=False, fillcolor=(128, 128, 128))

def brightness(img):
    factor = random.uniform(0.6, 1.5)
    return ImageEnhance.Brightness(img).enhance(factor)

def zoom(img):
    factor = random.uniform(0.75, 0.95)
    w, h = img.size
    cw, ch = int(w * factor), int(h * factor)
    x1 = random.randint(0, w - cw)
    y1 = random.randint(0, h - ch)
    cropped = img.crop((x1, y1, x1 + cw, y1 + ch))
    return cropped.resize(SIZE, Image.LANCZOS)

def shear(img):
    sv = random.uniform(-0.25, 0.25)
    return img.transform(SIZE, Image.AFFINE,
                         (1, sv, -sv * SIZE[1] / 2, 0, 1, 0),
                         resample=Image.BICUBIC, fillcolor=(128, 128, 128))

def contrast(img):
    factor = random.uniform(0.6, 1.5)
    return ImageEnhance.Contrast(img).enhance(factor)

AUGMENTATIONS = [h_flip, v_flip, rotate, brightness, zoom, shear, contrast]

def augment_one(img: Image.Image) -> Image.Image:
    ops = random.sample(AUGMENTATIONS, k=random.randint(2, 4))
    for op in ops:
        img = op(img)
    # ensure correct size after all ops
    if img.size != SIZE:
        img = img.resize(SIZE, Image.LANCZOS)
    return img

# ── Helpers ────────────────────────────────────────────────────────────────────
def count_images(folder: Path) -> int:
    if not folder.exists():
        return 0
    return sum(1 for f in folder.iterdir() if f.suffix.lower() in IMG_EXTS)

def next_index(folder: Path, split: str, cls: str) -> int:
    prefix = f"{split}_{cls}_"
    indices = []
    for f in folder.iterdir():
        if f.stem.startswith(prefix):
            try:
                indices.append(int(f.stem[len(prefix):]))
            except ValueError:
                pass
    return max(indices, default=0) + 1

def generate_augmented(src_files, folder, split, cls, n_needed, label=""):
    if not src_files or n_needed <= 0:
        return 0
    idx = next_index(folder, split, cls)
    generated = 0
    pool = src_files[:]
    pbar = tqdm(total=n_needed, desc=label, unit="img")
    while generated < n_needed:
        src = random.choice(pool)
        try:
            with Image.open(src) as img:
                img = img.convert("RGB")
                aug = augment_one(img)
                out_name = f"{split}_{cls}_{idx:05d}.jpg"
                aug.save(folder / out_name, "JPEG", quality=92)
                idx += 1
                generated += 1
                pbar.update(1)
        except Exception:
            pass
    pbar.close()
    return generated

# ── Compute targets per split ──────────────────────────────────────────────────
targets = {}
for split in SPLITS:
    per_cls = {cls: count_images(DST / split / cls) for cls in CLASSES}
    target = max(per_cls.values())
    targets[split] = target

print(f"\nTargets  ->  studio: {targets['studio']:,}   raw: {targets['raw']:,}")
print("raw/organic gets 10x heavy augmentation (special case)\n")

# ── Run augmentation ───────────────────────────────────────────────────────────
aug_summary = {}   # (split, cls) -> (before, after, generated)

for split in SPLITS:
    target = targets[split]
    for cls in CLASSES:
        folder = DST / split / cls
        before = count_images(folder)
        src_files = [f for f in folder.iterdir() if f.suffix.lower() in IMG_EXTS]

        # Special case: raw/organic gets 10x
        if split == "raw" and cls == "organic":
            n_needed = before * 10
            flag = f"  *** HEAVY AUG (10x): raw/organic {before} -> {before + n_needed} ***"
        else:
            n_needed = max(0, target - before)
            flag = ""

        generated = generate_augmented(
            src_files, folder, split, cls, n_needed,
            label=f"aug {split}/{cls}"
        )

        after = before + generated
        aug_summary[(split, cls)] = (before, after, generated)

        if flag:
            print(flag)

# ── Print new distribution ─────────────────────────────────────────────────────
print(f"\n{'='*72}")
print(f"  POST-AUGMENTATION CLASS DISTRIBUTION")
print(f"{'='*72}")

for split in SPLITS:
    target = targets[split]
    print(f"\n  {split.upper()} split  (target per class: {target:,})")
    print(f"  {'Class':<14} {'before':>8} {'added':>8} {'after':>8}   bar")
    print(f"  {'-'*60}")
    split_after_max = max(aug_summary[(split, cls)][1] for cls in CLASSES)
    for cls in CLASSES:
        before, after, generated = aug_summary[(split, cls)]
        bar_len = int(after / split_after_max * 24)
        bar = "#" * bar_len
        note = " [10x]" if (split == "raw" and cls == "organic") else ""
        print(f"  {cls:<14} {before:>8,} {generated:>8,} {after:>8,}   [{bar:<24}]{note}")

print(f"\n{'='*72}")
print(f"  COMBINED TOTALS")
print(f"{'='*72}")
print(f"  {'Class':<14} {'studio':>10} {'raw':>10} {'total':>10}")
print(f"  {'-'*50}")
grand = 0
for cls in CLASSES:
    s = aug_summary[("studio", cls)][1]
    r = aug_summary[("raw", cls)][1]
    t = s + r
    grand += t
    print(f"  {cls:<14} {s:>10,} {r:>10,} {t:>10,}")
print(f"  {'-'*50}")
s_tot = sum(aug_summary[("studio", cls)][1] for cls in CLASSES)
r_tot = sum(aug_summary[("raw", cls)][1] for cls in CLASSES)
print(f"  {'TOTAL':<14} {s_tot:>10,} {r_tot:>10,} {grand:>10,}")
print(f"{'='*72}")
