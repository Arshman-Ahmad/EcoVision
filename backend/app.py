import io
import json
import logging
import uuid
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS
from PIL import Image

import sys
from database import (init_db, save_scan, get_history, get_stats,
                       save_ewaste_analysis, get_ewaste_count, get_ewaste_history)
from inference import run_single, run_dustbin

# E-waste pipeline (optional import — backend still works if ewaste folder missing)
try:
    _EWASTE_DIR = str(Path(__file__).parent.parent / "ewaste")
    if _EWASTE_DIR not in sys.path:
        sys.path.insert(0, _EWASTE_DIR)
    from ewaste_pipeline import analyze_ewaste as _analyze_ewaste
    _EWASTE_OK = True
    _EWASTE_ERR = ""
except Exception as _e:
    _EWASTE_OK = False
    _EWASTE_ERR = str(_e)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024          # 10 MB
ALLOWED_EXT      = {".jpg", ".jpeg", ".png", ".webp"}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Initialise DB tables on startup (no-op if already created)
init_db()
log.info("EcoVision backend ready — DB initialised, uploads dir: %s", UPLOAD_DIR)
if _EWASTE_OK:
    log.info("E-waste pipeline loaded OK")
else:
    log.warning("E-waste pipeline NOT loaded: %s", _EWASTE_ERR)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _save_upload(file) -> str:
    """Persist an uploaded file to UPLOAD_DIR with a UUID name. Returns the path."""
    ext  = Path(file.filename).suffix.lower() if file.filename else ".jpg"
    name = f"{uuid.uuid4().hex}{ext}"
    path = UPLOAD_DIR / name
    file.save(str(path))
    return str(path)


def _err(msg: str, status: int = 400):
    return jsonify({"success": False, "error": msg}), status


def _validate_image(req):
    """
    Full image validation pipeline.
    Returns (file, None) on success, or (None, error_response) on any failure.
    The file's stream is left at position 0 so it can be saved normally.
    """
    # 1. Field present
    if "image" not in req.files:
        return None, _err("No image file provided")
    f = req.files["image"]
    if not f.filename:
        return None, _err("No image file provided")

    # 2. Extension allowed
    ext = Path(f.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        return None, _err("Invalid file type. Please upload JPG, PNG or WEBP")

    # 3. Size — read into memory so we can also use it for PIL check
    data = f.read()
    if len(data) > MAX_UPLOAD_BYTES:
        return None, _err("File too large. Maximum size is 10MB")

    # 4. Valid image content
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
    except Exception:
        return None, _err("Corrupted or invalid image file")

    # Reset stream so _save_upload can write from the beginning
    f.seek(0)
    return f, None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "model": "loaded"})


@app.post("/api/scan/single")
def scan_single():
    file, err = _validate_image(request)
    if err:
        return err

    image_path = _save_upload(file)
    log.info("POST /api/scan/single  image=%s", Path(image_path).name)

    try:
        result = run_single(image_path)
    except Exception:
        log.error("run_single failed", exc_info=True)
        return _err("Model inference failed. Please try again", 500)

    if result["success"]:
        result["low_confidence"] = result["confidence"] < 0.75
        label            = result["label"]
        organic_count    = 1 if label == "organic" else 0
        recyclable_count = 1 if label in ("plastic", "paper", "cardboard", "glass", "metal") else 0
        trash_count      = 1 if label == "trash" else 0
        save_scan(
            mode="single",
            image_path=image_path,
            results=result,
            total_items=1,
            organic_count=organic_count,
            recyclable_count=recyclable_count,
            trash_count=trash_count,
            overall_confidence=result["confidence"],
        )

    return jsonify(result)


@app.post("/api/scan/dustbin")
def scan_dustbin():
    file, err = _validate_image(request)
    if err:
        return err

    image_path = _save_upload(file)
    log.info("POST /api/scan/dustbin  image=%s", Path(image_path).name)

    try:
        result = run_dustbin(image_path)
    except Exception:
        log.error("run_dustbin failed", exc_info=True)
        return _err("Model inference failed. Please try again", 500)

    if result["success"]:
        save_scan(
            mode="dustbin",
            image_path=image_path,
            results=result,
            total_items=result["total_items"],
            organic_count=result["organic_count"],
            recyclable_count=result["recyclable_count"],
            trash_count=result["trash_count"],
            overall_confidence=result["overall_accuracy"],
        )

    return jsonify(result)


@app.get("/api/history")
def history():
    page     = max(1, request.args.get("page",     1,  type=int))
    per_page = min(50, max(1, request.args.get("per_page", 20, type=int)))
    mode_arg = request.args.get("mode", "all").lower()
    mode     = mode_arg if mode_arg in ("single", "dustbin") else None

    rows, total = get_history(page=page, per_page=per_page, mode=mode)
    for row in rows:
        row["results"] = json.loads(row.pop("results_json"))

    total_pages = max(1, (total + per_page - 1) // per_page)
    return jsonify({
        "scans": rows,
        "pagination": {
            "page":        page,
            "per_page":    per_page,
            "total_scans": total,
            "total_pages": total_pages,
            "has_next":    page < total_pages,
            "has_prev":    page > 1,
        },
    })


@app.get("/api/stats")
def stats():
    s = get_stats()
    total_items = s["total_organic"] + s["total_recyclable"] + s["total_trash"]

    def pct(n):
        return round(n / total_items * 100, 1) if total_items else 0.0

    return jsonify({
        "total_scans":           s["total_scans"],
        "total_organic":         s["total_organic"],
        "total_recyclable":      s["total_recyclable"],
        "total_trash":           s["total_trash"],
        "avg_accuracy":          round(s["avg_accuracy"], 4),
        "total_ewaste_analyses": get_ewaste_count(),
        "waste_distribution": {
            "organic":    pct(s["total_organic"]),
            "recyclable": pct(s["total_recyclable"]),
            "trash":      pct(s["total_trash"]),
        },
    })


# ── E-Waste ───────────────────────────────────────────────────────────────────

@app.post("/api/ewaste/analyze")
def ewaste_analyze():
    if not _EWASTE_OK:
        return _err("E-waste module not available: " + _EWASTE_ERR, 503)

    body = request.get_json(silent=True) or {}

    required = ["device_type", "brand_tier", "age_years", "battery_health",
                "condition_score", "ram_gb", "storage_gb", "repair_history",
                "original_price_pkr", "city"]
    missing = [k for k in required if k not in body]
    if missing:
        return _err(f"Missing fields: {', '.join(missing)}")

    try:
        result = _analyze_ewaste(
            device_type        = str(body["device_type"]),
            brand_tier         = int(body["brand_tier"]),
            age_years          = float(body["age_years"]),
            battery_health     = int(body["battery_health"]),
            condition_score    = int(body["condition_score"]),
            ram_gb             = int(body["ram_gb"]),
            storage_gb         = int(body["storage_gb"]),
            repair_history     = int(body["repair_history"]),
            original_price_pkr = int(body["original_price_pkr"]),
            city               = str(body["city"]),
        )
    except Exception:
        log.error("ewaste analyze failed", exc_info=True)
        return _err("E-waste analysis failed. Please try again.", 500)

    save_ewaste_analysis(
        device_type          = str(body["device_type"]),
        city                 = str(body["city"]),
        disposal_label       = result["disposal_label"],
        confidence           = result["confidence"],
        toxicity_score       = result["toxicity_score"],
        estimated_resale_pkr = result["estimated_resale_pkr"],
        carbon_saved_kg      = result["carbon_saved_kg"],
    )

    result["success"] = True
    log.info("POST /api/ewaste/analyze  device=%s city=%s -> %s",
             body["device_type"], body["city"], result["disposal_label"])
    return jsonify(result)


@app.get("/api/ewaste/history")
def ewaste_history_list():
    page     = max(1, request.args.get("page",     1,  type=int))
    per_page = min(50, max(1, request.args.get("per_page", 20, type=int)))
    rows, total = get_ewaste_history(page=page, per_page=per_page)
    total_pages = max(1, (total + per_page - 1) // per_page)
    return jsonify({
        "analyses":   rows,
        "pagination": {
            "page":        page,
            "per_page":    per_page,
            "total":       total,
            "total_pages": total_pages,
            "has_next":    page < total_pages,
            "has_prev":    page > 1,
        },
    })


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("Starting EcoVision Flask backend on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
