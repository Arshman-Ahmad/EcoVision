import random
import shutil
from pathlib import Path
from PIL import Image, ImageEnhance

SOURCE_DIR = Path("dataset_final")
TARGET_DIR = Path("dataset_balanced")
TARGET_COUNT = 8_000
CLASSES = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]
SOURCES = ["raw", "studio"]
SPLITS = ["train", "val", "test"]
SEED = 42

random.seed(SEED)


def augment_image(img: Image.Image) -> Image.Image:
    w, h = img.size

    if random.random() > 0.5:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)

    angle = random.uniform(-20, 20)
    img = img.rotate(angle, expand=False)

    factor = random.uniform(0.7, 1.3)
    img = ImageEnhance.Brightness(img).enhance(factor)

    zoom = random.uniform(0.85, 1.0)
    nw, nh = int(w * zoom), int(h * zoom)
    left = random.randint(0, w - nw)
    top = random.randint(0, h - nh)
    img = img.crop((left, top, left + nw, top + nh)).resize((w, h), Image.LANCZOS)

    shear = random.uniform(-0.15, 0.15)
    img = img.transform(
        (w, h), Image.AFFINE,
        (1, shear, -shear * h / 2, 0, 1, 0),
        resample=Image.BILINEAR,
    )

    return img


def image_paths(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return [f for f in folder.iterdir() if f.suffix.lower() in {".jpg", ".jpeg", ".png"}]


def count_images(folder: Path) -> int:
    return len(image_paths(folder))


# ── Balance train ─────────────────────────────────────────────────────────────
print("Balancing train split...")
print("=" * 60)

for cls in CLASSES:
    all_images: list[tuple[Path, str]] = []
    for src in SOURCES:
        for p in image_paths(SOURCE_DIR / "train" / src / cls):
            all_images.append((p, src))

    total = len(all_images)

    if total >= TARGET_COUNT:
        selected = random.sample(all_images, TARGET_COUNT)
        for img_path, src in selected:
            dst = TARGET_DIR / "train" / src / cls / img_path.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(img_path, dst)
        print(f"  {cls:<12} undersampled  {total:>6,} -> {TARGET_COUNT:,}")

    else:
        for img_path, src in all_images:
            dst = TARGET_DIR / "train" / src / cls / img_path.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(img_path, dst)

        needed = TARGET_COUNT - total
        shuffled = all_images[:]
        random.shuffle(shuffled)

        errors = 0
        for i in range(needed):
            if i % 500 == 0 and i > 0:
                print(f"    ... {i:,}/{needed:,} augmented")
            img_path, src = shuffled[i % len(shuffled)]
            try:
                img = Image.open(img_path).convert("RGB")
                img = augment_image(img)
                aug_name = f"aug_{i:05d}_{img_path.stem}.jpg"
                dst = TARGET_DIR / "train" / src / cls / aug_name
                dst.parent.mkdir(parents=True, exist_ok=True)
                img.save(dst, quality=95)
            except Exception as e:
                errors += 1
                if errors <= 3:
                    print(f"    Warning: {img_path.name}: {e}")

        suffix = f"  ({errors} errors)" if errors else ""
        print(f"  {cls:<12} augmented     {total:>6,} -> {TARGET_COUNT:,}  (+{needed:,}){suffix}")

# ── Copy val and test unchanged ───────────────────────────────────────────────
print("\nCopying val/ and test/ unchanged...")
for split in ("val", "test"):
    for src in SOURCES:
        for cls in CLASSES:
            src_folder = SOURCE_DIR / split / src / cls
            dst_folder = TARGET_DIR / split / src / cls
            if src_folder.exists():
                dst_folder.mkdir(parents=True, exist_ok=True)
                for img in src_folder.iterdir():
                    if img.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                        shutil.copy2(img, dst_folder / img.name)

# ── Final distribution table ──────────────────────────────────────────────────
print("\n" + "=" * 65)
print(f"{'Class':<12} {'Train':>10} {'Val':>10} {'Test':>10} {'Total':>10}")
print("=" * 65)

split_totals = {s: 0 for s in SPLITS}
grand_total = 0

for cls in CLASSES:
    counts = {
        split: sum(count_images(TARGET_DIR / split / src / cls) for src in SOURCES)
        for split in SPLITS
    }
    row_total = sum(counts.values())
    grand_total += row_total
    for split in SPLITS:
        split_totals[split] += counts[split]
    print(
        f"{cls:<12} {counts['train']:>10,} {counts['val']:>10,}"
        f" {counts['test']:>10,} {row_total:>10,}"
    )

print("-" * 65)
print(
    f"{'TOTAL':<12} {split_totals['train']:>10,} {split_totals['val']:>10,}"
    f" {split_totals['test']:>10,} {grand_total:>10,}"
)
print("=" * 65)
