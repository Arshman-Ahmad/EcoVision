"""
Fine-tune ecovision_vit.pth on a real-world dataset.

Steps
  1. Build real_world_finetune/  (50 raw test imgs per class + 3 phone photos)
  2. Fine-tune with lr=1e-5, epochs=10, batch=16
  3. Save best checkpoint back to models/ecovision_vit.pth
  4. Test the 3 phone photos (top-3 predictions)
  5. Quick accuracy check on full dataset_balanced/test/
"""

import os, shutil, random, time
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import transforms, datasets
from transformers import ViTForImageClassification
from PIL import Image
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
CLASSES      = ["cardboard", "glass", "metal", "organic", "paper", "plastic", "trash"]
VIT_CKPT     = Path("models/ecovision_vit.pth")
FT_DIR       = Path("real_world_finetune")
RAW_TEST     = Path("dataset_balanced/test/raw")
PHONE_IMAGES = {
    "plastic": Path(r"C:\Users\PC49\test images\plastic.jpeg"),
    "trash":   Path(r"C:\Users\PC49\test images\shoes.jpeg"),
    "glass":   Path(r"C:\Users\PC49\test images\Glass.jpeg"),
}
N_PER_CLASS  = 50
LR           = 1e-5
EPOCHS       = 10
BATCH        = 16
IMG_SIZE     = 224
VAL_SPLIT    = 0.15   # 15 % of fine-tune set used for validation
device       = torch.device("cuda" if torch.cuda.is_available() else "cpu")


# ── 1. Build fine-tuning dataset ──────────────────────────────────────────────
print("\n[1/5] Building real_world_finetune/ dataset ...")

if FT_DIR.exists():
    shutil.rmtree(FT_DIR)

for cls in CLASSES:
    out_dir = FT_DIR / cls
    out_dir.mkdir(parents=True)

    # Copy N_PER_CLASS random images from dataset_balanced/test/raw/<cls>/
    src_dir = RAW_TEST / cls
    imgs = sorted(src_dir.glob("*"))
    random.seed(42)
    selected = random.sample(imgs, min(N_PER_CLASS, len(imgs)))
    for i, img in enumerate(selected):
        shutil.copy(img, out_dir / f"ds_{i:03d}{img.suffix}")

    # Add real-world phone photos for plastic, glass, trash
    if cls in PHONE_IMAGES and PHONE_IMAGES[cls].exists():
        shutil.copy(PHONE_IMAGES[cls], out_dir / f"real_{cls}{PHONE_IMAGES[cls].suffix}")
        print(f"  {cls}: {len(selected)} dataset imgs + 1 real-world photo")
    else:
        print(f"  {cls}: {len(selected)} dataset imgs")

total_imgs = sum(len(list((FT_DIR / c).glob("*"))) for c in CLASSES)
print(f"  Total: {total_imgs} images across {len(CLASSES)} classes")


# ── 2. DataLoaders ────────────────────────────────────────────────────────────
print("\n[2/5] Preparing DataLoaders ...")

train_tf = transforms.Compose([
    transforms.Resize((IMG_SIZE + 32, IMG_SIZE + 32)),
    transforms.RandomCrop(IMG_SIZE),
    transforms.RandomHorizontalFlip(),
    transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2, hue=0.05),
    transforms.RandomRotation(15),
    transforms.RandomGrayscale(p=0.05),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

val_tf = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

full_ds = datasets.ImageFolder(FT_DIR)
# Verify label order matches CLASSES
assert [full_ds.classes[i] for i in range(len(CLASSES))] == CLASSES, \
    f"Class order mismatch: {full_ds.classes} vs {CLASSES}"

n_val   = max(1, int(len(full_ds) * VAL_SPLIT))
n_train = len(full_ds) - n_val
train_ds, val_ds = random_split(full_ds, [n_train, n_val],
                                generator=torch.Generator().manual_seed(42))

# Apply different transforms via wrapper
class TransformSubset(torch.utils.data.Dataset):
    def __init__(self, subset, tf):
        self.subset = subset
        self.tf = tf
    def __len__(self):
        return len(self.subset)
    def __getitem__(self, idx):
        path, label = self.subset.dataset.samples[self.subset.indices[idx]]
        img = Image.open(path).convert("RGB")
        return self.tf(img), label

train_loader = DataLoader(TransformSubset(train_ds, train_tf),
                          batch_size=BATCH, shuffle=True,  num_workers=0, pin_memory=False)
val_loader   = DataLoader(TransformSubset(val_ds,   val_tf),
                          batch_size=BATCH, shuffle=False, num_workers=0, pin_memory=False)
print(f"  Train: {n_train} | Val: {n_val}")


# ── 3. Load model ──────────────────────────────────────────────────────────────
print("\n[3/5] Loading model ...")

model = ViTForImageClassification.from_pretrained(
    "google/vit-base-patch16-224",
    num_labels=len(CLASSES),
    ignore_mismatched_sizes=True,
    id2label={i: c for i, c in enumerate(CLASSES)},
    label2id={c: i for i, c in enumerate(CLASSES)},
)
model.load_state_dict(torch.load(VIT_CKPT, map_location=device, weights_only=False))
model.to(device)
print(f"  Loaded {VIT_CKPT} on {device}")

# Slightly higher lr for classifier head, lower for backbone
param_groups = [
    {"params": model.vit.parameters(),        "lr": LR},
    {"params": model.classifier.parameters(), "lr": LR * 10},
]
optimizer = torch.optim.AdamW(param_groups, weight_decay=0.01)
scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)
criterion = nn.CrossEntropyLoss()


# ── 4. Fine-tune ──────────────────────────────────────────────────────────────
print(f"\n[4/5] Fine-tuning — {EPOCHS} epochs, lr={LR}, batch={BATCH} ...")
print("-" * 60)

best_val_acc = 0.0
best_state   = None

for epoch in range(1, EPOCHS + 1):
    t0 = time.time()

    # Train
    model.train()
    train_loss, train_correct = 0.0, 0
    for imgs, labels in train_loader:
        imgs, labels = imgs.to(device), labels.to(device)
        optimizer.zero_grad()
        out  = model(pixel_values=imgs).logits
        loss = criterion(out, labels)
        loss.backward()
        optimizer.step()
        train_loss    += loss.item() * len(imgs)
        train_correct += (out.argmax(1) == labels).sum().item()

    # Validate
    model.eval()
    val_loss, val_correct = 0.0, 0
    with torch.no_grad():
        for imgs, labels in val_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            out  = model(pixel_values=imgs).logits
            loss = criterion(out, labels)
            val_loss    += loss.item() * len(imgs)
            val_correct += (out.argmax(1) == labels).sum().item()

    scheduler.step()

    tr_acc  = train_correct / n_train * 100
    val_acc = val_correct   / n_val   * 100
    elapsed = time.time() - t0

    marker = " <-- best" if val_acc > best_val_acc else ""
    print(f"  Epoch {epoch:02d}/{EPOCHS}  "
          f"train_loss={train_loss/n_train:.4f}  train_acc={tr_acc:.1f}%  "
          f"val_acc={val_acc:.1f}%  ({elapsed:.0f}s){marker}")

    if val_acc > best_val_acc:
        best_val_acc = val_acc
        best_state   = {k: v.cpu().clone() for k, v in model.state_dict().items()}

print(f"\n  Best val accuracy: {best_val_acc:.1f}%")
torch.save(best_state, VIT_CKPT)
print(f"  Saved best checkpoint -> {VIT_CKPT}")


# ── 5. Test the 3 phone images (top-3) ────────────────────────────────────────
print("\n[5a/5] Testing the 3 real-world phone images ...")
print("=" * 60)

infer_tf = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

model.load_state_dict({k: v.to(device) for k, v in best_state.items()})
model.eval()

for true_label, path in [("plastic", PHONE_IMAGES["plastic"]),
                          ("trash",   PHONE_IMAGES["trash"]),
                          ("glass",   PHONE_IMAGES["glass"])]:
    img    = Image.open(path).convert("RGB")
    tensor = infer_tf(img).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(pixel_values=tensor).logits, dim=-1)[0]
    top3  = torch.topk(probs, 3)
    pred  = CLASSES[top3.indices[0].item()]
    conf  = top3.values[0].item() * 100
    ok    = "CORRECT" if pred == true_label else "WRONG"

    print(f"\n  {path.name}  (expected: {true_label})")
    print(f"  Prediction : {pred.upper()}  {conf:.2f}%  [{ok}]")
    print(f"  Top 3:")
    for val, idx in zip(top3.values.tolist(), top3.indices.tolist()):
        bar = "#" * int(val * 100 / 5)
        print(f"    {CLASSES[idx]:<12} {val*100:6.2f}%  {bar}")


# ── 6. Full test-set accuracy ─────────────────────────────────────────────────
print("\n\n[5b/5] Evaluating on full dataset_balanced/test/ ...")
print("=" * 60)

full_test_tf = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

for split in ["raw", "studio"]:
    split_path = Path("dataset_balanced/test") / split
    if not split_path.exists():
        continue
    ds   = datasets.ImageFolder(split_path, transform=full_test_tf)
    loader = DataLoader(ds, batch_size=32, shuffle=False, num_workers=2)

    correct, total = 0, 0
    per_class = {c: [0, 0] for c in ds.classes}   # [correct, total]
    model.eval()
    with torch.no_grad():
        for imgs, labels in loader:
            imgs, labels = imgs.to(device), labels.to(device)
            preds = model(pixel_values=imgs).logits.argmax(1)
            for p, l in zip(preds.tolist(), labels.tolist()):
                cls = ds.classes[l]
                per_class[cls][1] += 1
                if p == l:
                    correct += 1
                    per_class[cls][0] += 1
            total += len(labels)

    overall = correct / total * 100
    print(f"\n  [{split}]  overall accuracy: {overall:.2f}%  ({correct}/{total})")
    for cls, (c, t) in per_class.items():
        acc = c / t * 100 if t else 0
        bar = "#" * int(acc / 5)
        print(f"    {cls:<12} {acc:6.2f}%  ({c}/{t})  {bar}")

print("\nDone.")
