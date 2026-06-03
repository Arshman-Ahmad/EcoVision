# 🌿 EcoVision — AI-Powered Waste Management & Recycling System

> Identify each item. Classify smartly. Build a cleaner tomorrow.

![Python](https://img.shields.io/badge/Python-3.12-blue) ![Accuracy](https://img.shields.io/badge/Accuracy-95.67%25-brightgreen) ![Models](https://img.shields.io/badge/AI%20Models-3-orange) ![License](https://img.shields.io/badge/License-MIT-green)

---

## 📌 Overview

EcoVision is a full-stack AI web application for waste management and recycling. It combines multiple AI models into a unified platform with two core modules:

- **Waste Classification Module** — classify individual waste items or entire dustbin contents from photos using a Vision Transformer + YOLOv11 hybrid pipeline
- **E-Waste Analyzer Module** — get AI-powered disposal recommendations for old electronic devices using Random Forest models with Pakistani market context

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔍 Scan Waste | Upload a single waste image → instant classification into 7 classes |
| 🗑️ Scan Dustbin | Upload a dustbin photo → detect and classify multiple waste items with bounding boxes |
| ⚡ E-Waste Analyzer | Enter device details → get Recycle/Refurbish/Resell/Safe Dispose recommendation with PKR resale value |
| 📊 Dashboard | Analytics with waste distribution charts, daily scans, accuracy trends |
| 📋 History | Paginated scan history with filter by mode |
| 📚 Learn | Recycling awareness content including Pakistan e-waste statistics |

---

## 🤖 AI Models

### 1. Vision Transformer (ViT)
- **Model:** `google/vit-base-patch16-224` fine-tuned on custom waste dataset
- **Architecture:** 12 Transformer encoder layers, 86M parameters, 224×224 input
- **Dataset:** 99,833 images across 7 waste classes (hybrid of 5 Kaggle datasets)
- **Training:** 30 epochs, AdamW optimizer, RTX 4070 Super (~3 hours)
- **Accuracy:** 95.67% on 21,927 test images

### 2. YOLOv11
- **Model:** `yolo11n.pt` pretrained on COCO dataset
- **Role:** Object detection only — finds and localizes waste items in dustbin photos
- **Pipeline:** YOLOv11 detects → NMS removes duplicates → ViT classifies each crop
- **Fallback:** 2×2 grid fallback when YOLO detects fewer than 2 items

### 3. Random Forest (E-Waste)
- **Classifier:** 200 trees, predicts disposal action — 99.70% accuracy
- **Regressor:** 200 trees, predicts resale value in PKR — MAE ±PKR 2,595
- **Dataset:** 10,000 synthetic records covering 7 Pakistani device types across 5 cities

---

## 🗂️ Waste Classes

| Class | Bin | Color |
|---|---|---|
| 🌱 Organic | Green Bin (Compost) | Green |
| 🧴 Plastic | Blue Bin (Recycle) | Blue |
| 📰 Paper | Blue Bin (Recycle) | Blue |
| 📦 Cardboard | Blue Bin (Recycle) | Blue |
| 🍾 Glass | Blue Bin (Recycle) | Blue |
| 🥫 Metal | Blue Bin (Recycle) | Blue |
| 🗑️ Trash | Red Bin (General Waste) | Red |

---

## 🏗️ Project Structure

```
EcoVision/
├── run.bat                    ← Double-click to start everything
├── run.py                     ← Launches Flask + Streamlit together
├── hybrid_pipeline.py         ← Core AI engine (ViT + YOLOv11 + NMS)
├── models/
│   ├── ecovision_vit.pth      ← Trained ViT weights (343MB, not in repo)
│   └── yolo11n.pt             ← YOLOv11 COCO weights (5.6MB, not in repo)
├── backend/
│   ├── app.py                 ← Flask REST API (6 endpoints)
│   ├── inference.py           ← Inference wrappers + bin mapping
│   ├── database.py            ← SQLite database management
│   └── uploads/               ← Uploaded images (UUID named)
├── frontend/
│   ├── app.py                 ← Main Streamlit entry point
│   ├── components/sidebar.py  ← Navigation sidebar
│   ├── pages/
│   │   ├── scan_waste.py      ← Single item classification page
│   │   ├── scan_dustbin.py    ← Multi-object dustbin scan page
│   │   ├── ewaste.py          ← E-Waste analyzer page
│   │   ├── dashboard.py       ← Analytics dashboard
│   │   ├── history.py         ← Scan history page
│   │   └── learn.py           ← Recycling awareness page
│   └── utils/api.py           ← Flask API calls
└── ewaste/
    ├── data_generator.py      ← Synthetic dataset generator
    ├── train_ewaste.py        ← Random Forest training script
    ├── ewaste_pipeline.py     ← E-Waste inference pipeline
    └── ewaste_pakistan_dataset.csv ← 10,000 record dataset
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.12
- NVIDIA GPU recommended (CUDA) for fast inference
- 10GB free disk space

### Step 1 — Clone the repository
```bash
git clone https://github.com/Arshman-Ahmad/EcoVision.git
cd EcoVision
```

### Step 2 — Install dependencies
```bash
pip install torch torchvision transformers timm ultralytics flask flask-cors streamlit plotly pandas requests pillow numpy scikit-learn huggingface_hub opencv-python joblib
```

### Step 3 — Download model weights

The model weights are not included in the repository due to file size limits.

Download from HuggingFace Model Hub:
```python
from huggingface_hub import hf_hub_download
import os
os.makedirs("models", exist_ok=True)
hf_hub_download(repo_id="arshmanahmad99/ecovision-model", filename="ecovision_vit.pth", local_dir="models")
hf_hub_download(repo_id="arshmanahmad99/ecovision-model", filename="yolo11n.pt", local_dir="models")
```

### Step 4 — Train E-Waste model
```bash
python ewaste/train_ewaste.py
```

### Step 5 — Run EcoVision
```bash
# Windows — double click run.bat
# Or from terminal:
python run.py
```

Then open http://localhost:8501 in your browser.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check if backend is running |
| POST | `/api/scan/single` | Classify single waste image |
| POST | `/api/scan/dustbin` | Detect and classify dustbin contents |
| POST | `/api/ewaste/analyze` | Analyze e-waste device |
| GET | `/api/history` | Get paginated scan history |
| GET | `/api/stats` | Get aggregate statistics |

---

## 📊 Results

### ViT Classification Results

| Class | Precision | Recall | F1-Score |
|---|---|---|---|
| Organic | 0.98 | 1.00 | 0.99 |
| Plastic | 0.98 | 0.99 | 0.99 |
| Glass | 0.97 | 0.99 | 0.98 |
| Paper | 0.95 | 0.98 | 0.97 |
| Cardboard | 0.98 | 0.97 | 0.97 |
| Metal | 0.94 | 0.94 | 0.94 |
| Trash | 0.90 | 0.84 | 0.86 |
| **Overall** | **0.96** | **0.96** | **0.96** |

### E-Waste Model Results

| Model | Metric | Value |
|---|---|---|
| RF Classifier | Accuracy | 99.70% |
| RF Regressor | MAE | PKR 2,595 |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Deep Learning | PyTorch, HuggingFace Transformers, Ultralytics |
| Machine Learning | scikit-learn (Random Forest) |
| Backend | Flask, Flask-CORS, SQLite |
| Frontend | Streamlit, Plotly |
| Data Processing | NumPy, Pandas, Pillow, OpenCV |
| Version Control | Git, GitHub |

---

## ⚠️ Known Limitations

- Glass items can be misclassified on complex backgrounds
- YOLOv11 uses COCO pretrained weights (not waste-specific)
- Cloud deployment not available on free tier due to model size
- Best results with clear, well-lit photos where object fills the frame

---

## 👨‍💻 Author

**Arshman Ahmad**  
f2024-0548@bnu.edu.pk  
AI Lab Project — BeaconHouse National University

---

## 🌍 Contributing to a Cleaner Future

> "The greatest threat to our planet is the belief that someone else will save it."
