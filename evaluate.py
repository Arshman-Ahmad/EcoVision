import torch
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from torch.utils.data import DataLoader, ConcatDataset
from torchvision import datasets, transforms
from transformers import ViTForImageClassification
from sklearn.metrics import (
    confusion_matrix, classification_report,
    accuracy_score, precision_score, recall_score, f1_score,
)
from pathlib import Path
from tqdm import tqdm

# ── Config ────────────────────────────────────────────────────────────────────
CLASSES     = ["cardboard", "glass", "metal", "organic", "paper", "plastic", "trash"]
MODEL_PATH  = Path("models/ecovision_vit.pth")
DATA_DIR    = Path("dataset_balanced")
RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)
IMG_SIZE    = 224
BATCH_SIZE  = 64

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Device: {device}")

# ── Load model ────────────────────────────────────────────────────────────────
print(f"Loading {MODEL_PATH}...")
model = ViTForImageClassification.from_pretrained(
    "google/vit-base-patch16-224",
    num_labels=len(CLASSES),
    ignore_mismatched_sizes=True,
    id2label={i: c for i, c in enumerate(CLASSES)},
    label2id={c: i for i, c in enumerate(CLASSES)},
)
model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
model.eval().to(device)

# ── Dataset ───────────────────────────────────────────────────────────────────
tf = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

parts = []
for src in ("raw", "studio"):
    folder = DATA_DIR / "test" / src
    if folder.exists():
        parts.append(datasets.ImageFolder(str(folder), transform=tf))
test_ds     = ConcatDataset(parts)
test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
print(f"Test set: {len(test_ds):,} images")

# ── Inference ─────────────────────────────────────────────────────────────────
all_preds, all_labels = [], []
with torch.no_grad():
    for imgs, labels in tqdm(test_loader, desc="Evaluating"):
        imgs = imgs.to(device)
        out  = model(pixel_values=imgs).logits
        all_preds.extend(out.argmax(1).cpu().numpy())
        all_labels.extend(labels.numpy())

all_preds  = np.array(all_preds)
all_labels = np.array(all_labels)

# ── Metrics ───────────────────────────────────────────────────────────────────
overall_acc = accuracy_score(all_labels, all_preds)
precision   = precision_score(all_labels, all_preds, average="weighted")
recall      = recall_score(all_labels, all_preds, average="weighted")
f1          = f1_score(all_labels, all_preds, average="weighted")

print("\n" + "=" * 50)
print("EcoVision ViT — Test Evaluation")
print("=" * 50)
print(f"Overall accuracy : {overall_acc:.4f}  ({overall_acc*100:.2f}%)")
print(f"Weighted precision: {precision:.4f}")
print(f"Weighted recall  : {recall:.4f}")
print(f"Weighted F1      : {f1:.4f}")

print("\nPer-class accuracy:")
cm = confusion_matrix(all_labels, all_preds)
for i, cls in enumerate(CLASSES):
    cls_acc = cm[i, i] / cm[i].sum() if cm[i].sum() > 0 else 0
    print(f"  {cls:<12} {cls_acc:.4f}  ({cls_acc*100:.1f}%)")

report = classification_report(all_labels, all_preds, target_names=CLASSES)
print("\nFull Classification Report:")
print(report)

# ── Save report ───────────────────────────────────────────────────────────────
report_path = RESULTS_DIR / "classification_report.txt"
with open(report_path, "w") as f:
    f.write("EcoVision ViT — Test Evaluation\n")
    f.write("=" * 50 + "\n")
    f.write(f"Overall accuracy : {overall_acc:.4f}  ({overall_acc*100:.2f}%)\n")
    f.write(f"Weighted precision: {precision:.4f}\n")
    f.write(f"Weighted recall  : {recall:.4f}\n")
    f.write(f"Weighted F1      : {f1:.4f}\n\n")
    f.write(report)
print(f"\nSaved report to {report_path}")

# ── Confusion matrix plot ─────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=CLASSES, yticklabels=CLASSES, ax=ax)
ax.set_title(f"Confusion Matrix (Test) — Accuracy: {overall_acc*100:.2f}%")
ax.set_xlabel("Predicted")
ax.set_ylabel("True")
plt.tight_layout()

cm_path = RESULTS_DIR / "confusion_matrix.png"
plt.savefig(cm_path, dpi=150)
print(f"Saved confusion matrix to {cm_path}")
