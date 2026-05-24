import os
import time
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, ConcatDataset
from torch.amp import GradScaler, autocast
from torchvision import datasets, transforms
from transformers import ViTForImageClassification
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from sklearn.metrics import confusion_matrix, classification_report
from pathlib import Path
from tqdm import tqdm

# ── Config ────────────────────────────────────────────────────────────────────
DATA_DIR    = Path("dataset_balanced")
MODEL_SAVE  = Path("models/ecovision_vit.pth")
RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

CLASSES     = ["organic", "plastic", "paper", "cardboard", "glass", "metal", "trash"]
NUM_CLASSES = len(CLASSES)
BATCH_SIZE  = 32
LR          = 2e-4
MAX_EPOCHS  = 30
PATIENCE    = 5
IMG_SIZE    = 224
MODEL_NAME  = "google/vit-base-patch16-224"
SEED        = 42

torch.manual_seed(SEED)
np.random.seed(SEED)

# ── Transforms ────────────────────────────────────────────────────────────────
train_tf = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(15),
    transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])
eval_tf = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

def build_dataset(split, tf):
    parts = []
    for src in ("raw", "studio"):
        folder = DATA_DIR / split / src
        if folder.exists():
            parts.append(datasets.ImageFolder(str(folder), transform=tf))
    if not parts:
        raise FileNotFoundError(f"No data under {DATA_DIR / split}")
    return ConcatDataset(parts)


def run_epoch(model, loader, optimizer, scaler, criterion, device, train=True):
    model.train() if train else model.eval()
    total_loss, correct, total = 0.0, 0, 0
    ctx = torch.enable_grad() if train else torch.no_grad()
    with ctx:
        for imgs, labels in tqdm(loader, desc="train" if train else "eval ", leave=False):
            imgs, labels = imgs.to(device), labels.to(device)
            with autocast("cuda", enabled=(device.type == "cuda")):
                out  = model(pixel_values=imgs).logits
                loss = criterion(out, labels)
            if train:
                optimizer.zero_grad()
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            total_loss += loss.item() * imgs.size(0)
            correct    += (out.argmax(1) == labels).sum().item()
            total      += imgs.size(0)
    return total_loss / total, correct / total


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
        print(f"GPU Utilization at start: {torch.cuda.memory_allocated(0)/1e6:.1f} MB allocated")

    # ── Datasets ──────────────────────────────────────────────────────────────
    print("Loading datasets...")
    train_ds = build_dataset("train", train_tf)
    val_ds   = build_dataset("val",   eval_tf)
    test_ds  = build_dataset("test",  eval_tf)
    print(f"  train: {len(train_ds):,}  val: {len(val_ds):,}  test: {len(test_ds):,}")

    # num_workers=0 required on Windows outside a __main__ spawn guard
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,
                              num_workers=0, pin_memory=(device.type == "cuda"))
    val_loader   = DataLoader(val_ds,   batch_size=BATCH_SIZE, shuffle=False,
                              num_workers=0, pin_memory=(device.type == "cuda"))
    test_loader  = DataLoader(test_ds,  batch_size=BATCH_SIZE, shuffle=False,
                              num_workers=0, pin_memory=(device.type == "cuda"))

    # ── Model ─────────────────────────────────────────────────────────────────
    print(f"Loading {MODEL_NAME}...")
    model = ViTForImageClassification.from_pretrained(
        MODEL_NAME,
        num_labels=NUM_CLASSES,
        ignore_mismatched_sizes=True,
        id2label={i: c for i, c in enumerate(CLASSES)},
        label2id={c: i for i, c in enumerate(CLASSES)},
    )
    model = model.to(device)

    optimizer = AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    scheduler = CosineAnnealingLR(optimizer, T_max=MAX_EPOCHS)
    criterion = nn.CrossEntropyLoss()
    scaler    = GradScaler("cuda", enabled=(device.type == "cuda"))

    # ── Training loop ─────────────────────────────────────────────────────────
    history = {"train_loss": [], "val_loss": [], "train_acc": [], "val_acc": []}
    best_val_acc, best_epoch, no_improve = 0.0, 0, 0

    print("\nTraining started...")
    for epoch in range(1, MAX_EPOCHS + 1):
        t0 = time.time()
        tr_loss, tr_acc = run_epoch(model, train_loader, optimizer, scaler, criterion, device, train=True)
        vl_loss, vl_acc = run_epoch(model, val_loader,   optimizer, scaler, criterion, device, train=False)
        scheduler.step()
        elapsed = time.time() - t0

        history["train_loss"].append(tr_loss)
        history["val_loss"].append(vl_loss)
        history["train_acc"].append(tr_acc)
        history["val_acc"].append(vl_acc)

        marker = ""
        if vl_acc > best_val_acc:
            best_val_acc = vl_acc
            best_epoch   = epoch
            no_improve   = 0
            torch.save(model.state_dict(), MODEL_SAVE)
            marker = "  <-- best"
        else:
            no_improve += 1

        print(f"Epoch {epoch:02d}/{MAX_EPOCHS}  "
              f"loss {tr_loss:.4f}/{vl_loss:.4f}  "
              f"acc {tr_acc:.4f}/{vl_acc:.4f}  "
              f"({elapsed:.0f}s){marker}")

        if no_improve >= PATIENCE:
            print(f"Early stopping at epoch {epoch} (no val improvement for {PATIENCE} epochs)")
            break

    # ── Evaluate test ──────────────────────────────────────────────────────────
    print(f"\nBest val acc: {best_val_acc:.4f} at epoch {best_epoch}")
    model.load_state_dict(torch.load(MODEL_SAVE, map_location=device))
    _, test_acc = run_epoch(model, test_loader, optimizer, scaler, criterion, device, train=False)

    print(f"\nFinal Results:")
    print(f"  Train accuracy : {history['train_acc'][best_epoch-1]:.4f}")
    print(f"  Val   accuracy : {best_val_acc:.4f}")
    print(f"  Test  accuracy : {test_acc:.4f}")

    # ── Confusion matrix & curves ──────────────────────────────────────────────
    model.eval()
    all_preds, all_labels = [], []
    with torch.no_grad():
        for imgs, labels in tqdm(test_loader, desc="collecting preds"):
            imgs = imgs.to(device)
            out  = model(pixel_values=imgs).logits
            all_preds.extend(out.argmax(1).cpu().numpy())
            all_labels.extend(labels.numpy())

    cm = confusion_matrix(all_labels, all_preds)

    fig, axes = plt.subplots(1, 3, figsize=(22, 6))

    axes[0].plot(history["train_loss"], label="Train Loss")
    axes[0].plot(history["val_loss"],   label="Val Loss")
    axes[0].set_title("Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()

    axes[1].plot([a * 100 for a in history["train_acc"]], label="Train Acc")
    axes[1].plot([a * 100 for a in history["val_acc"]],   label="Val Acc")
    axes[1].axhline(90, color="red", linestyle="--", linewidth=0.8, label="90% target")
    axes[1].set_title("Accuracy (%)")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()

    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=CLASSES, yticklabels=CLASSES, ax=axes[2])
    axes[2].set_title("Confusion Matrix (Test)")
    axes[2].set_xlabel("Predicted")
    axes[2].set_ylabel("True")

    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "vit_results.png", dpi=150)
    print(f"\nSaved results to {RESULTS_DIR / 'vit_results.png'}")

    report = classification_report(all_labels, all_preds, target_names=CLASSES)
    print("\nClassification Report (Test):")
    print(report)


if __name__ == "__main__":
    main()
