import json
import csv
from pathlib import Path

import numpy as np
from PIL import Image
from torchvision import datasets


ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = (
    ROOT.parent
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = ROOT / "models"

class_names = json.loads(
    (MODEL_DIR / "class_names_v4.json").read_text(encoding="utf-8")
)

split = json.loads(
    (MODEL_DIR / "split_indices_v4.json").read_text(encoding="utf-8")
)

dataset = datasets.ImageFolder(str(DATASET_DIR))

selected_indices = [
    i for i, (_, label) in enumerate(dataset.samples)
    if dataset.classes[label] in class_names
]

if len(selected_indices) != split["dataset_size"]:
    raise ValueError("Dataset size mismatch.")

if [
    str(dataset.samples[i][0]) for i in selected_indices
] != split["image_paths"]:
    raise ValueError("Dataset image paths do not match saved split.")

test_indices = [
    selected_indices[i] for i in split["test_indices"]
]

output_path = MODEL_DIR / "leaf_area_audit_v4.csv"

results = []

print("Starting leaf-area audit...")
print("Total test images:", len(test_indices))

for count, index in enumerate(test_indices, start=1):

    image_path, label = dataset.samples[index]

    with Image.open(image_path) as image:
        array = np.array(image.convert("RGB"))

    # Diagnostic measure: pixels brighter than 20 in any RGB channel.
    mask = np.max(array, axis=2) > 20

    visible_percentage = float(mask.mean() * 100)

    results.append({
        "image": image_path,
        "class": dataset.classes[label],
        "visible_area_percent": round(visible_percentage, 4),
        "below_0.5_percent": visible_percentage < 0.5,
        "below_1_percent": visible_percentage < 1,
        "below_2_percent": visible_percentage < 2,
        "below_5_percent": visible_percentage < 5,
    })

    if count % 500 == 0:
        print(f"Processed: {count}/{len(test_indices)}")


with open(output_path, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=results[0].keys()
    )
    writer.writeheader()
    writer.writerows(results)


print("\n========== LEAF AREA AUDIT ==========")
print("Total images:", len(results))

for threshold in [0.5, 1, 2, 5]:
    count = sum(
        row[f"below_{threshold}_percent"]
        for row in results
    )
    print(f"Below {threshold}% visible area: {count}")

print("\nAudit saved to:", output_path)