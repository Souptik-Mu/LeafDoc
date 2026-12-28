import csv
import json
import sys
from pathlib import Path
from collections import Counter

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from app.ml.model_v5 import PlantDiseaseModelV5

split_path = ROOT / "models" / "split_indices_v5_clean.json"
classes_path = ROOT / "models" / "class_names_v5_clean.json"

with open(split_path, encoding="utf-8") as f:
    split = json.load(f)

with open(classes_path, encoding="utf-8") as f:
    classes = json.load(f)

test_indices = split["test_indices"]
image_paths = split["image_paths"]

class_to_idx = {name: i for i, name in enumerate(classes)}
matrix = [[0 for _ in classes] for _ in classes]

correct = 0
failures = []
confusion_pairs = Counter()

print("Loading existing V5 model...")
model = PlantDiseaseModelV5()
print(f"Starting evaluation of {len(test_indices)} original test images...")

for count, image_index in enumerate(test_indices, start=1):
    image_path = Path(image_paths[image_index])
    actual_class = image_path.parent.name

    try:
        actual_idx = class_to_idx[actual_class]

        with Image.open(image_path) as image:
            predictions = model.predict(image.convert("RGB"))

        predicted_class = predictions[0].class_label
        predicted_idx = class_to_idx[predicted_class]

        matrix[actual_idx][predicted_idx] += 1

        if actual_idx == predicted_idx:
            correct += 1
        else:
            confusion_pairs[(actual_class, predicted_class)] += 1

    except Exception as exc:
        failures.append({
            "image": str(image_path),
            "error": str(exc)
        })

    if count % 500 == 0 or count == len(test_indices):
        print(f"Processed {count}/{len(test_indices)}")

models_dir = ROOT / "models"

matrix_path = models_dir / "confusion_matrix_v5_clean_rebuilt.csv"
pairs_path = models_dir / "confusion_pairs_v5_clean.csv"
report_path = models_dir / "confusion_matrix_v5_clean_rebuilt_report.json"

with open(matrix_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["Actual / Predicted"] + classes)

    for actual_class, row in zip(classes, matrix):
        writer.writerow([actual_class] + row)

with open(pairs_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["Actual", "Predicted", "Count"])

    for (actual, predicted), amount in confusion_pairs.most_common():
        writer.writerow([actual, predicted, amount])

successful = len(test_indices) - len(failures)

report = {
    "model_version": split["version"],
    "test_images_expected": len(test_indices),
    "inference_successful": successful,
    "inference_failures": len(failures),
    "correct": correct,
    "incorrect": successful - correct,
    "accuracy": correct / successful if successful else None,
    "confusion_matrix_csv": str(matrix_path),
    "confusion_pairs_csv": str(pairs_path),
    "failures": failures
}

with open(report_path, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4)

print("\n========== V5 REBUILT EVALUATION ==========")
print("Successful:", successful)
print("Failures:", len(failures))
print("Correct:", correct)
print("Incorrect:", successful - correct)
print("Accuracy:", report["accuracy"])
print("\nSaved files:")
print(matrix_path)
print(pairs_path)
print(report_path)
