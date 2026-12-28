import csv
import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from app.ml.model_v5 import PlantDiseaseModelV5

with open(ROOT / "models" / "split_indices_v5_clean.json", encoding="utf-8") as f:
    split = json.load(f)

model = PlantDiseaseModelV5()

actual_target = "Tomato___Early_blight"
predicted_target = "Tomato___Septoria_leaf_spot"

results = []

for count, index in enumerate(split["test_indices"], 1):
    path = Path(split["image_paths"][index])

    if path.parent.name != actual_target:
        continue

    with Image.open(path) as image:
        predictions = model.predict(image.convert("RGB"))

    top = predictions[0]

    if top.class_label == predicted_target:
        results.append({
            "actual": actual_target,
            "predicted": top.class_label,
            "confidence": top.score,
            "image_path": str(path)
        })

output = ROOT / "models" / "early_blight_to_septoria_images_v5.csv"

with open(output, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=["actual", "predicted", "confidence", "image_path"])
    writer.writeheader()
    writer.writerows(results)

print("Matching images:", len(results))
for item in results:
    print(f"{item['confidence']:.4f} | {Path(item['image_path']).name}")

print("Saved:", output)
