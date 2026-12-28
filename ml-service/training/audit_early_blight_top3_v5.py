import csv
import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from app.ml.model_v5 import PlantDiseaseModelV5

csv_path = ROOT / "models" / "early_blight_to_septoria_images_v5.csv"
output = ROOT / "models" / "early_blight_to_septoria_top3_v5.csv"

model = PlantDiseaseModelV5()

with open(csv_path, newline="", encoding="utf-8-sig") as f:
    images = list(csv.DictReader(f))

rows = []

for item in images:
    path = Path(item["image_path"])

    with Image.open(path) as img:
        predictions = model.predict(img.convert("RGB"))

    row = {"image": path.name}

    for rank, prediction in enumerate(predictions[:3], 1):
        row[f"top{rank}_class"] = prediction.class_label
        row[f"top{rank}_confidence"] = round(prediction.score, 4)

    rows.append(row)

with open(output, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "image",
        "top1_class", "top1_confidence",
        "top2_class", "top2_confidence",
        "top3_class", "top3_confidence"
    ])
    writer.writeheader()
    writer.writerows(rows)

for row in rows:
    print("\n", row["image"])
    for rank in range(1, 4):
        print(
            f'  Top {rank}: {row[f"top{rank}_class"]} '
            f'({row[f"top{rank}_confidence"]:.2%})'
        )

print("\nSaved:", output)
