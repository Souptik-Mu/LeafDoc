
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from ml.model_v5 import PlantDiseaseModelV5


DATASET_DIR = (
    ROOT.parent / "dataset" / "plantvillage dataset" / "segmented"
)
MODEL_DIR = ROOT / "models"

# Load V5 model and class names
model = PlantDiseaseModelV5()

class_names = json.loads(
    (MODEL_DIR / "class_names_v5_clean.json").read_text(
        encoding="utf-8"
    )
)

split = json.loads(
    (MODEL_DIR / "split_indices_v5_clean.json").read_text(
        encoding="utf-8"
    )
)

# Load excluded image paths
excluded_file = ROOT / "training" / "excluded_images_v5.txt"

excluded_paths = {
    str((ROOT / line.strip()).resolve())
    for line in excluded_file.read_text(encoding="utf-8").splitlines()
    if line.strip()
}

# Load original ImageFolder dataset
dataset = datasets.ImageFolder(str(DATASET_DIR))

# Select supported classes and exclude exactly the four V5 images
selected_samples = [
    (path, label)
    for path, label in dataset.samples
    if (
        dataset.classes[label] in class_names
        and str(Path(path).resolve()) not in excluded_paths
    )
]

# Verify clean dataset integrity
if len(selected_samples) != split["dataset_size"]:
    raise ValueError(
        f"Dataset size mismatch: {len(selected_samples)} "
        f"!= {split['dataset_size']}"
    )

actual_paths = [
    str(Path(path).resolve()) for path, _ in selected_samples
]

saved_paths = [
    str(Path(path).resolve()) for path in split["image_paths"]
]

if actual_paths != saved_paths:
    raise ValueError("V5 image paths do not match saved clean split.")

test_indices = split["test_indices"]

if len(test_indices) != 6246:
    raise ValueError("Unexpected V5 test image count.")

if len(set(test_indices)) != len(test_indices):
    raise ValueError("Duplicate test indices found.")

if any(i < 0 or i >= len(selected_samples) for i in test_indices):
    raise ValueError("Invalid test index found.")

# Run independent inference
actual = []
predicted = []
wrong_predictions = []
inference_failures = []

print("\nStarting V5 CLEAN independent inference test...")
print("Total test images:", len(test_indices))

for count, index in enumerate(test_indices, start=1):

    image_path, label = selected_samples[index]
    actual_class = dataset.classes[label]

    try:
        with Image.open(image_path) as image:
            results = model.predict(image)

        predicted_class = results[0].class_label
        confidence = results[0].score

        actual.append(actual_class)
        predicted.append(predicted_class)

        if predicted_class != actual_class:
            wrong_predictions.append({
                "image": image_path,
                "actual": actual_class,
                "predicted": predicted_class,
                "confidence": confidence,
                "error": "",
            })

    except Exception as error:
        inference_failures.append({
            "image": image_path,
            "actual": actual_class,
            "predicted": "INFERENCE_ERROR",
            "confidence": "",
            "error": str(error),
        })

    if count % 500 == 0:
        print(f"Processed {count}/{len(test_indices)}")

# Combine wrong predictions and inference failures
all_errors = wrong_predictions + inference_failures

print("\n========== V5 CLEAN INFERENCE RESULTS ==========")

print("Total test images:", len(test_indices))
print("Successful predictions:", len(actual))
print("Inference failures:", len(inference_failures))

if actual:
    print("Accuracy:", accuracy_score(actual, predicted))

    print(
        "Balanced accuracy:",
        balanced_accuracy_score(actual, predicted)
    )

    print(
        "Macro F1:",
        f1_score(
            actual,
            predicted,
            labels=class_names,
            average="macro",
            zero_division=0,
        ),
    )

print("Incorrect predictions:", len(wrong_predictions))
print("Total errors:", len(all_errors))

output_path = MODEL_DIR / "inference_errors_v5_clean.csv"

with open(
    output_path,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "image",
            "actual",
            "predicted",
            "confidence",
            "error",
        ],
    )

    writer.writeheader()
    writer.writerows(all_errors)

print("\nError report saved:", output_path)
print("\nV5 CLEAN INDEPENDENT TEST COMPLETED.")
