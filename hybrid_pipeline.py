"""
EcoVision Hybrid Inference Pipeline
- YOLO11n : object detection (find items in a dustbin photo)
- ViT     : image classification (identify what each item is)
"""
from pathlib import Path
import torch
import numpy as np
from PIL import Image
from torchvision import transforms
from transformers import ViTForImageClassification
from ultralytics import YOLO

# ── Config ────────────────────────────────────────────────────────────────────
CLASSES    = ["cardboard", "glass", "metal", "organic", "paper", "plastic", "trash"]
VIT_CKPT   = Path("models/ecovision_vit.pth")
YOLO_CKPT  = Path("models/yolo11n.pt")
IMG_SIZE   = 224
CONF_THRESH = 0.25

BIN_MAP = {
    "organic"   : ("Green Bin",  "Compost"),
    "plastic"   : ("Blue Bin",   "Recycle"),
    "paper"     : ("Blue Bin",   "Recycle"),
    "cardboard" : ("Blue Bin",   "Recycle"),
    "glass"     : ("Blue Bin",   "Recycle"),
    "metal"     : ("Blue Bin",   "Recycle"),
    "trash"     : ("Red Bin",    "General Waste"),
}

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ── Preprocessing ─────────────────────────────────────────────────────────────
_transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])

# ── Lazy-loaded singletons ────────────────────────────────────────────────────
_vit_model  = None
_yolo_model = None


def _remap_vit_keys(state_dict: dict) -> dict:
    """Checkpoint is already saved in transformers ViT key format — no remapping needed."""
    return state_dict


def _load_vit():
    global _vit_model
    if _vit_model is None:
        print("Loading ViT model...")
        model = ViTForImageClassification.from_pretrained(
            "google/vit-base-patch16-224",
            num_labels=len(CLASSES),
            ignore_mismatched_sizes=True,
            id2label={i: c for i, c in enumerate(CLASSES)},
            label2id={c: i for i, c in enumerate(CLASSES)},
        )
        raw_sd = torch.load(VIT_CKPT, map_location=device, weights_only=True)
        sd = _remap_vit_keys(raw_sd)
        model.load_state_dict(sd)
        model.eval().to(device)
        _vit_model = model
    return _vit_model


def _load_yolo():
    global _yolo_model
    if _yolo_model is None:
        print("Loading YOLO model...")
        _yolo_model = YOLO(str(YOLO_CKPT))
    return _yolo_model


# ── NMS helper ───────────────────────────────────────────────────────────────
def _iou(a: list, b: list) -> float:
    """Compute Intersection-over-Union for two [x1,y1,x2,y2] boxes."""
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area_a + area_b - inter)


def _nms(detections: list, iou_thresh: float = 0.5) -> list:
    """
    Non-Maximum Suppression: sort by ViT confidence descending, then suppress
    any box that overlaps an already-kept box by more than iou_thresh.
    """
    if len(detections) <= 1:
        return detections
    sorted_dets = sorted(detections, key=lambda d: d["confidence"], reverse=True)
    kept = []
    for det in sorted_dets:
        if all(_iou(det["bbox"], k["bbox"]) <= iou_thresh for k in kept):
            kept.append(det)
    return kept


# ── Public API ────────────────────────────────────────────────────────────────
def classify_single(image_path: str) -> dict:
    """
    Classify a single image using the ViT model.
    Returns: {class_label, confidence, bin, disposal}
    """
    model = _load_vit()
    img   = Image.open(image_path).convert("RGB")
    tensor = _transform(img).unsqueeze(0).to(device)

    with torch.no_grad():
        logits = model(pixel_values=tensor).logits
        probs  = torch.softmax(logits, dim=-1)[0]

    conf, idx   = probs.max(0)
    label       = CLASSES[idx.item()]
    bin_name, disposal = BIN_MAP[label]

    return {
        "class"      : label,
        "confidence" : round(conf.item(), 4),
        "bin"        : bin_name,
        "disposal"   : disposal,
    }


def _classify_crop(vit, img: Image.Image, bbox: tuple) -> dict:
    """Crop img to bbox, run ViT, return detection dict."""
    x1, y1, x2, y2 = bbox
    crop   = img.crop((x1, y1, x2, y2))
    tensor = _transform(crop).unsqueeze(0).to(device)
    with torch.no_grad():
        logits = vit(pixel_values=tensor).logits
        probs  = torch.softmax(logits, dim=-1)[0]
    conf, idx        = probs.max(0)
    conf_val         = round(conf.item(), 4)
    label            = CLASSES[idx.item()]
    bin_name, disposal = BIN_MAP[label]
    return {
        "bbox"      : list(bbox),
        "class"     : label,
        "confidence": conf_val,
        "bin"       : bin_name,
        "disposal"  : disposal,
        "uncertain" : conf_val < 0.6,
    }


def classify_dustbin(image_path: str) -> list[dict]:
    """
    Run YOLO detection on a dustbin image, then classify each detected crop
    with ViT.  When YOLO returns fewer than 2 items, a 2x2 grid fallback
    is also run so that organic waste invisible to YOLO still gets picked up.
    Returns list of: {bbox, class_label, confidence, bin, disposal, uncertain, source}
    """
    yolo  = _load_yolo()
    vit   = _load_vit()
    img   = Image.open(image_path).convert("RGB")
    w, h  = img.size

    # ── 1. YOLO detection ──────────────────────────────────────────────────────
    yolo_results = yolo(image_path, conf=CONF_THRESH, verbose=False)
    boxes        = yolo_results[0].boxes

    detections = []
    for box in boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        d = _classify_crop(vit, img, (x1, y1, x2, y2))
        d["source"] = "yolo"
        detections.append(d)

    # ── 2. Grid fallback (triggered when YOLO finds fewer than 2 items) ────────
    if len(detections) < 2:
        mw, mh = w // 2, h // 2
        quadrants = [
            (0,   0,   mw,  mh),   # top-left
            (mw,  0,   w,   mh),   # top-right
            (0,   mh,  mw,  h),    # bottom-left
            (mw,  mh,  w,   h),    # bottom-right
        ]
        for bbox in quadrants:
            d = _classify_crop(vit, img, bbox)
            if d["confidence"] >= 0.65:
                d["source"]   = "grid"
                d["uncertain"] = False   # already passed the 0.65 gate
                detections.append(d)

    # ── 3. Whole-image fallback (nothing at all survived) ─────────────────────
    if not detections:
        result = classify_single(image_path)
        result["bbox"]      = [0, 0, w, h]
        result["note"]      = "no objects detected — classified full image"
        result["uncertain"] = result["confidence"] < 0.6
        result["source"]    = "fallback"
        return [result]

    return _nms(detections, iou_thresh=0.5)


# ── CLI test ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys, textwrap
    from pathlib import Path

    if not VIT_CKPT.exists():
        print(f"ERROR: {VIT_CKPT} not found. Run train_vit.py first.")
        sys.exit(1)

    # Use first available test image for a quick demo
    test_img = None
    for cls in ["organic", "plastic", "trash"]:
        for src in ("raw", "studio"):
            folder = Path(f"dataset_balanced/test/{src}/{cls}")
            imgs   = list(folder.glob("*.jpg"))[:1] if folder.exists() else []
            if imgs:
                test_img = imgs[0]
                break
        if test_img:
            break

    if test_img is None:
        print("No test images found. Provide a path as argument.")
        sys.exit(1)

    print(f"\n--- classify_single({test_img.name}) ---")
    r = classify_single(str(test_img))
    print(f"  Class      : {r['class']}")
    print(f"  Confidence : {r['confidence']:.2%}")
    print(f"  Bin        : {r['bin']} ({r['disposal']})")

    print(f"\n--- classify_dustbin({test_img.name}) ---")
    detections = classify_dustbin(str(test_img))
    for i, d in enumerate(detections, 1):
        print(f"  Object {i}: {d['class']} ({d['confidence']:.2%}) "
              f"-> {d['bin']} | bbox={d['bbox']}")
