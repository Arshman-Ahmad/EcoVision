# EcoVision

AI-powered waste classification system that identifies waste items from photos and tells you which bin they belong to.

Upload a single item photo to get an instant classification, or photograph a full dustbin to detect and classify every item inside it.

---

## Requirements

- Python 3.12
- NVIDIA GPU (recommended — CPU inference works but is slow)
- ~4 GB disk space for model weights and dataset

---

## Installation

```bash
# 1. Clone or download the project
cd EcoVision

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
pip install transformers ultralytics flask flask-cors streamlit plotly pandas pillow scikit-learn tqdm
```

---

## How to Run

**Option A — double-click (Windows):**

```
run.bat
```

**Option B — terminal:**

```bash
python run.py
```

Both options start Flask and Streamlit together. Flask is ready first; Streamlit launches automatically once the backend confirms healthy.

---

## How to Access

Open your browser at:

```
http://localhost:8501
```

The REST API is available at `http://localhost:5000` if you want to call it directly.

---

## Features

| Page | Description |
|---|---|
| Scan Waste | Upload a single item — get class, bin, and recycling tip |
| Scan Dustbin | Upload a bin photo — detect all items with bounding boxes |
| Dashboard | Charts: waste distribution, daily scan trends, item frequency |
| History | Browse all past scans with per-scan details |
| Learn | Guide to waste segregation and recycling best practices |

---

## Model Accuracy

| Metric | Value |
|---|---|
| Overall accuracy | **95.67%** |
| Classes | cardboard, glass, metal, organic, paper, plastic, trash |
| Evaluation set | Balanced test split (studio + raw images) |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Classification | Vision Transformer (ViT) — `google/vit-base-patch16-224`, fine-tuned |
| Detection | YOLOv11n — object detection for multi-item dustbin scans |
| Backend | Flask 3.x + Flask-CORS, SQLite (scan history and stats) |
| Frontend | Streamlit 1.x, Plotly, Pandas |
| Image processing | Pillow, torchvision transforms |

---

## Project Structure

```
EcoVision/
├── run.py                  # Single-command launcher (Flask + Streamlit)
├── run.bat                 # Windows double-click shortcut
├── hybrid_pipeline.py      # ViT + YOLO inference pipeline
├── train_vit.py            # ViT fine-tuning script
├── evaluate.py             # Evaluation and metrics
├── models/
│   ├── ecovision_vit.pth   # Fine-tuned ViT weights
│   └── yolo11n.pt          # YOLOv11 weights
├── backend/
│   ├── app.py              # Flask API (5 endpoints)
│   ├── inference.py        # Inference wrappers
│   └── database.py         # SQLite persistence
├── frontend/
│   ├── app.py              # Streamlit entry point
│   ├── pages/              # scan_waste, scan_dustbin, dashboard, history, learn
│   ├── components/         # sidebar
│   └── utils/              # api.py HTTP client
└── dataset_balanced/       # Train / val / test images
```

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Liveness check |
| POST | `/api/scan/single` | Classify one item (field: `image`) |
| POST | `/api/scan/dustbin` | Detect all items in a bin (field: `image`) |
| GET | `/api/history` | Last 20 scans |
| GET | `/api/stats` | Aggregate counts and accuracy |
