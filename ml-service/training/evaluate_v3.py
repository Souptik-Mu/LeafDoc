
import json
import csv
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms, models

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
)


# ==================================================
# 1. PROJECT PATHS AND SETTINGS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"

IMAGE_SIZE = 224
BATCH_SIZE = 16


# ==================================================
# 2. MAIN EVALUATION PIPELINE
# ==================================================

def main():

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("Using device:", device)
    print("Loading V3 dataset...")

    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(
            f"Dataset directory not found: {DATASET_DIR}"
        )

    if not MODEL_DIR.is_dir():
        raise FileNotFoundError(
            f"Model directory not found: {MODEL_DIR}"
        )

    # --------------------------------------------------
    # LOAD V3 CLASS NAMES
    # --------------------------------------------------

    class_names_path = MODEL_DIR / "class_names_v3.json"

    if not class_names_path.is_file():
        raise FileNotFoundError(
            f"V3 class names not found: {class_names_path}"
        )

    with open(
        class_names_path,
        "r",
        encoding="utf-8",
    ) as file:

        class_names = json.load(file)

    if not isinstance(class_names, list) or not class_names:
        raise ValueError("Invalid class names file.")

    if len(class_names) != len(set(class_names)):
        raise ValueError("Duplicate class names found.")

    class_to_model_index = {
        name: index
        for index, name in enumerate(class_names)
    }

    # --------------------------------------------------
    # LOAD DATASET
    # --------------------------------------------------

    transform = transforms.Compose([

        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

        transforms.ToTensor(),

        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225],
        ),
    ])

    dataset = datasets.ImageFolder(
        str(DATASET_DIR),
        transform=transform,
    )

    missing_classes = [
        name for name in class_names
        if name not in dataset.class_to_idx
    ]

    if missing_classes:
        raise ValueError(
            f"Missing dataset classes: {missing_classes}"
        )

    # Select only classes used during training.
    selected_indices = [
        index
        for index, (_, label) in enumerate(dataset.samples)
        if dataset.classes[label] in class_to_model_index
    ]

    print("Selected classes:", len(class_names))
    print("Selected images:", len(selected_indices))

    # --------------------------------------------------
    # LOAD EXACT V3 TRAINING SPLIT
    # --------------------------------------------------

    split_path = MODEL_DIR / "split_indices_v3.json"

    if not split_path.is_file():
        raise FileNotFoundError(
            f"V3 dataset split not found: {split_path}"
        )

    with open(
        split_path,
        "r",
        encoding="utf-8",
    ) as file:

        split_data = json.load(file)

    if split_data.get("method") != "StratifiedGroupKFold_SHA256":
        raise ValueError(
            "Saved split is not the expected V3 "
            "SHA-256 group-aware split."
        )

    current_image_paths = [
        str(dataset.samples[index][0])
        for index in selected_indices
    ]

    if current_image_paths != split_data["image_paths"]:
        raise ValueError(
            "Dataset image paths differ from the saved V3 split. "
            "Check whether the dataset has changed."
        )

    if class_names != split_data["class_names"]:
        raise ValueError(
            "Class names do not match the saved V3 split."
        )

    if len(selected_indices) != split_data["dataset_size"]:
        raise ValueError(
            "Dataset size does not match the saved V3 split."
        )

    train_indices = split_data["train_indices"]
    validation_indices = split_data["validation_indices"]
    saved_test_indices = split_data["test_indices"]

    all_split_indices = (
        train_indices
        + validation_indices
        + saved_test_indices
    )

    if (
        len(all_split_indices) != len(set(all_split_indices))
        or any(
            index < 0 or index >= len(selected_indices)
            for index in all_split_indices
        )
        or len(all_split_indices) != len(selected_indices)
        or set(all_split_indices) != set(range(len(selected_indices)))
    ):
        raise ValueError(
            "Invalid or incomplete indices in saved V3 split."
        )

    if not saved_test_indices:
        raise ValueError("Saved V3 test set is empty.")

    # Convert selected-list positions to ImageFolder indices.
    test_indices = [
        selected_indices[index]
        for index in saved_test_indices
    ]

    test_dataset = Subset(
        dataset,
        test_indices,
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    print("\nV3 Dataset split:")
    print("Training images:", len(train_indices))
    print("Validation images:", len(validation_indices))
    print("Independent test images:", len(test_dataset))

    # --------------------------------------------------
    # LOAD V3 MOBILENETV2 MODEL
    # --------------------------------------------------

    print("\nLoading V3 MobileNetV2 model...")

    model = models.mobilenet_v2(weights=None)

    model.classifier[1] = torch.nn.Linear(
        model.last_channel,
        len(class_names),
    )

    model_path = MODEL_DIR / "plant_disease_model_v3.pth"

    if not model_path.is_file():
        raise FileNotFoundError(
            f"V3 trained model not found: {model_path}"
        )

    state = torch.load(
        model_path,
        map_location=device,
        weights_only=True,
    )

    model.load_state_dict(state)
    model.to(device)
    model.eval()

    # --------------------------------------------------
    # PREDICT ON INDEPENDENT TEST SET
    # --------------------------------------------------

    y_true = []
    y_pred = []
    y_top3 = []
    confidence_scores = []

    print("\nEvaluating V3 independent test images...")

    with torch.inference_mode():

        for images, original_labels in test_loader:

            images = images.to(device)

            labels = [
                class_to_model_index[
                    dataset.classes[label.item()]
                ]
                for label in original_labels
            ]

            outputs = model(images)

            probabilities = torch.softmax(
                outputs,
                dim=1,
            )

            predictions = outputs.argmax(dim=1)

            top3_predictions = torch.topk(
                probabilities,
                k=min(3, len(class_names)),
                dim=1,
            ).indices

            y_true.extend(labels)

            y_pred.extend(
                predictions.cpu().tolist()
            )

            y_top3.extend(
                top3_predictions.cpu().tolist()
            )

            confidence_scores.extend(
                probabilities.max(dim=1).values.cpu().tolist()
            )

    if not y_true:
        raise ValueError("No V3 test predictions were generated.")

    # --------------------------------------------------
    # CALCULATE EVALUATION METRICS
    # --------------------------------------------------

    accuracy = accuracy_score(
        y_true,
        y_pred,
    )

    balanced_accuracy = balanced_accuracy_score(
        y_true,
        y_pred,
    )

    top3_accuracy = sum(
        actual in predicted
        for actual, predicted in zip(y_true, y_top3)
    ) / len(y_true)

    report_text = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
        target_names=class_names,
        zero_division=0,
    )

    report_data = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
        target_names=class_names,
        zero_division=0,
        output_dict=True,
    )

    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
    )

    per_class_accuracy = {}

    for index, class_name in enumerate(class_names):

        total_actual = matrix[index].sum()

        per_class_accuracy[class_name] = (
            float(matrix[index, index] / total_actual)
            if total_actual > 0
            else 0.0
        )

    mean_confidence = (
        sum(confidence_scores) / len(confidence_scores)
    )

    # --------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------

    print("\nV3 Independent Test Set Results")
    print("--------------------------------")

    print(f"Test images: {len(test_dataset)}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Balanced Accuracy: {balanced_accuracy:.2%}")
    print(f"Top-3 Accuracy: {top3_accuracy:.2%}")
    print(f"Mean Prediction Confidence: {mean_confidence:.2%}")

    print("\nPrecision, Recall and F1-score:")
    print(report_text)

    print("\nPer-class Accuracy:")

    for class_name, score in per_class_accuracy.items():
        print(f"{class_name}: {score:.2%}")

    print("\nConfusion Matrix:")
    print(matrix)

    # --------------------------------------------------
    # SAVE V3 EVALUATION RESULTS
    # --------------------------------------------------

    evaluation_results = {
        "evaluation_type": "V3 Independent Test Set",
        "model": "MobileNetV2",
        "version": "3.0.0",
        "split_method": "StratifiedGroupKFold_SHA256",
        "test_images": len(test_dataset),
        "number_of_classes": len(class_names),
        "accuracy": accuracy,
        "balanced_accuracy": balanced_accuracy,
        "top3_accuracy": top3_accuracy,
        "mean_prediction_confidence": mean_confidence,
        "per_class_accuracy": per_class_accuracy,
        "classification_report": report_data,
        "confusion_matrix": matrix.tolist(),
    }

    results_path = MODEL_DIR / "evaluation_report_v3.json"

    with open(
        results_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            evaluation_results,
            file,
            indent=4,
        )

    # --------------------------------------------------
    # SAVE V3 CONFUSION MATRIX CSV
    # --------------------------------------------------

    csv_path = MODEL_DIR / "confusion_matrix_v3.csv"

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.writer(file)

        writer.writerow(
            ["Actual / Predicted"] + class_names
        )

        for class_name, row in zip(class_names, matrix):
            writer.writerow(
                [class_name] + row.tolist()
            )

    print("\nV3 evaluation files saved successfully.")
    print("Evaluation results:", results_path)
    print("Confusion matrix:", csv_path)


if __name__ == "__main__":
    main()
