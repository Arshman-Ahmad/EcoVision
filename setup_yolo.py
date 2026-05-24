from pathlib import Path
from ultralytics import YOLO
import shutil

MODEL_DEST = Path("models/yolo11n.pt")

print("Downloading YOLOv11n weights...")
model = YOLO("yolo11n.pt")  # downloads to ultralytics cache on first use

# Copy to models/ for project-local access
cached = Path(model.ckpt_path) if hasattr(model, "ckpt_path") else Path("yolo11n.pt")
if cached.exists() and cached != MODEL_DEST:
    shutil.copy2(cached, MODEL_DEST)
    print(f"Saved to {MODEL_DEST}")
else:
    MODEL_DEST.parent.mkdir(exist_ok=True)
    if not MODEL_DEST.exists():
        model.save(str(MODEL_DEST))
    print(f"Weights at {MODEL_DEST}")

# Quick sanity test on a synthetic image
import numpy as np
from PIL import Image
import tempfile, os

print("\nRunning sanity test on a synthetic dustbin image...")
img_arr = np.random.randint(80, 200, (640, 640, 3), dtype=np.uint8)
with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
    tmp = f.name
    Image.fromarray(img_arr).save(tmp)

results = model(tmp, verbose=False)
boxes   = results[0].boxes
print(f"Detected {len(boxes)} object(s) in synthetic image")
print(f"Model info: {model.info(verbose=False)}")
os.unlink(tmp)

print("\nYOLOv11n setup complete.")
print(f"Weights saved to: {MODEL_DEST}")
print("NOTE: YOLO handles detection only; classification is done by the ViT model.")
