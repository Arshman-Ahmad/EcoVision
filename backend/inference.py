import os
import sys
import logging
from pathlib import Path

# hybrid_pipeline.py resolves model paths relative to cwd — pin it to project root
_PROJECT_ROOT = Path(__file__).parent.parent
os.chdir(_PROJECT_ROOT)
sys.path.insert(0, str(_PROJECT_ROOT))

from hybrid_pipeline import classify_single as _classify_single
from hybrid_pipeline import classify_dustbin as _classify_dustbin

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

# ── Per-class metadata ────────────────────────────────────────────────────────

_BIN_MAP = {
    "organic":   {"bin": "Green Bin", "action": "Compost",       "color": "#4CAF50"},
    "plastic":   {"bin": "Blue Bin",  "action": "Recycle",       "color": "#2196F3"},
    "paper":     {"bin": "Blue Bin",  "action": "Recycle",       "color": "#2196F3"},
    "cardboard": {"bin": "Blue Bin",  "action": "Recycle",       "color": "#2196F3"},
    "glass":     {"bin": "Blue Bin",  "action": "Recycle",       "color": "#2196F3"},
    "metal":     {"bin": "Blue Bin",  "action": "Recycle",       "color": "#2196F3"},
    "trash":     {"bin": "Red Bin",   "action": "General Waste", "color": "#f44336"},
}

_TIPS = {
    "organic":   "Banana peels and food scraps can be composted into natural fertilizer",
    "plastic":   "Please wash the plastic before recycling to keep it clean and reusable",
    "paper":     "Keep paper dry — wet paper cannot be recycled",
    "cardboard": "Flatten cardboard boxes before placing in the recycling bin",
    "glass":     "Remove lids and rinse glass bottles before recycling",
    "metal":     "Rinse cans and tins before placing in the recycling bin",
    "trash":     "This item cannot be recycled — place in general waste bin",
}

_ITEM_TYPE = {
    "organic":   "Organic",
    "plastic":   "Recyclable",
    "paper":     "Recyclable",
    "cardboard": "Recyclable",
    "glass":     "Recyclable",
    "metal":     "Recyclable",
    "trash":     "Trash",
}


# ── Public helpers ────────────────────────────────────────────────────────────

def get_bin_recommendation(label: str) -> dict:
    """Return bin name, action, and colour for a given waste class."""
    return _BIN_MAP.get(label, {"bin": "Unknown", "action": "Unknown", "color": "#9E9E9E"})


# ── Inference wrappers ────────────────────────────────────────────────────────

def run_single(image_path: str) -> dict:
    """
    Classify a single item image.
    Returns the flat dict expected by POST /api/scan/single.
    """
    try:
        log.info("classify_single <- %s", image_path)
        result = _classify_single(image_path)
        label  = result["class"]
        rec    = get_bin_recommendation(label)
        log.info("classify_single -> %s (%.2f%%)", label, result["confidence"] * 100)
        return {
            "success":    True,
            "label":      label,
            "confidence": result["confidence"],
            "bin":        rec["bin"],
            "action":     rec["action"],
            "color":      rec["color"],
            "tip":        _TIPS.get(label, ""),
        }
    except Exception as exc:
        log.error("run_single failed: %s", exc, exc_info=True)
        return {"success": False, "error": str(exc)}


def run_dustbin(image_path: str) -> dict:
    """
    Detect and classify every item in a dustbin image.
    Returns the nested dict expected by POST /api/scan/dustbin.
    """
    try:
        log.info("classify_dustbin <- %s", image_path)
        detections = _classify_dustbin(image_path)

        items = []
        for i, d in enumerate(detections, 1):
            label = d["class"]
            rec   = get_bin_recommendation(label)
            items.append({
                "id":         i,
                "label":      label,
                "type":       _ITEM_TYPE.get(label, "Unknown"),
                "confidence": d["confidence"],
                "bin":        rec["bin"],
                "action":     rec["action"],
                "color":      rec["color"],
                "bbox":       d["bbox"],
                "source":     d.get("source", "yolo"),
                "uncertain":  d.get("uncertain", False),
            })

        total_items      = len(items)
        organic_count    = sum(1 for it in items if it["label"] == "organic")
        recyclable_count = sum(1 for it in items if it["type"] == "Recyclable")
        trash_count      = sum(1 for it in items if it["label"] == "trash")
        overall_accuracy = (
            round(sum(it["confidence"] for it in items) / total_items, 4)
            if total_items else 0.0
        )

        log.info(
            "classify_dustbin -> %d items | organic=%d recyclable=%d trash=%d acc=%.2f%%",
            total_items, organic_count, recyclable_count, trash_count, overall_accuracy * 100,
        )
        return {
            "success":          True,
            "total_items":      total_items,
            "organic_count":    organic_count,
            "recyclable_count": recyclable_count,
            "trash_count":      trash_count,
            "overall_accuracy": overall_accuracy,
            "items":            items,
        }
    except Exception as exc:
        log.error("run_dustbin failed: %s", exc, exc_info=True)
        return {"success": False, "error": str(exc)}
