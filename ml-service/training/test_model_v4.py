import json
import csv
import sys
from pathlib import Path

from PIL import Image
from torchvision import datasets
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
)

sys.path.insert(0, "app")

from ml.model_v4 import PlantDiseaseModelV4


ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT.parent / "dataset" / "plantvillage dataset" / "segmented"
MODEL_DIR = ROOT / "models"

model = PlantDiseaseModelV4()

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

actual = []
predicted = []
wrong_predictions = []

print("Starting V4 inference test...")
print("Total test images:", len(test_indices))

for count, index in enumerate(test_indices, start=1):

    image_path, label = dataset.samples[index]
    actual_class = dataset.classes[label]

    with Image.open(image_path) as image:
        results = model.predict(image)

    predicted_class = results[0].class_label

    actual.append(actual_class)
    predicted.append(predicted_class)

    if predicted_class != actual_class:
        wrong_predictions.append({
            "image": image_path,
            "actual": actual_class,
            "predicted": predicted_class,
            "confidence": results[0].score,
        })

    if count % 500 == 0:
        print(f"Processed {count}/{len(test_indices)}")


print("\n========== V4 INFERENCE RESULTS ==========")

print("Test images:", len(actual))
print("Accuracy:", accuracy_score(actual, predicted))
print("Balanced accuracy:", balanced_accuracy_score(actual, predicted))
print("Macro F1:", f1_score(
    actual,
    predicted,
    labels=class_names,
    average="macro",
    zero_division=0,
))

print("Incorrect predictions:", len(wrong_predictions))

output_path = MODEL_DIR / "inference_errors_v4.csv"

with open(output_path, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["image", "actual", "predicted", "confidence"],
    )
    writer.writeheader()
    writer.writerows(wrong_predictions)

print("Error report saved:", output_path)