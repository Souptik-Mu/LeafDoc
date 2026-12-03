
import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms, models

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)


# --------------------------------------------------
# 1. PROJECT PATHS AND SETTINGS
# --------------------------------------------------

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
SEED = 42


# --------------------------------------------------
# 2. EVALUATION FUNCTION
# --------------------------------------------------

def main():

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("Using device:", device)
    print("Loading dataset...")

    # Load class names used during training
    with open(
        MODEL_DIR / "class_names.json",
        encoding="utf-8",
    ) as file:
        class_names = json.load(file)

    # Image preprocessing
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

    # Check that all trained classes exist
    missing_classes = [
        name for name in class_names
        if name not in dataset.class_to_idx
    ]

    if missing_classes:
        raise ValueError(
            f"Missing dataset classes: {missing_classes}"
        )

    # --------------------------------------------------
    # 3. SELECT TRAINING CLASSES
    # --------------------------------------------------

    selected_indices = [
        i
        for i, (_, label) in enumerate(dataset.samples)
        if dataset.classes[label] in class_names
    ]

    # Remap original ImageFolder labels to model labels
    selected_labels = [
        class_names.index(
            dataset.classes[dataset.samples[i][1]]
        )
        for i in selected_indices
    ]

    print("Selected classes:", len(class_names))
    print("Selected images:", len(selected_indices))

    # --------------------------------------------------
    # 4. RECREATE THE SAME 70/15/15 SPLIT
    # --------------------------------------------------

    all_positions = list(range(len(selected_indices)))

    # 70% training and 30% temporary data
    train_positions, temp_positions = train_test_split(
        all_positions,
        test_size=0.30,
        random_state=SEED,
        stratify=selected_labels,
    )

    # Divide temporary data into 15% validation and 15% testing
    temp_labels = [
        selected_labels[i]
        for i in temp_positions
    ]

    val_positions, test_positions = train_test_split(
        temp_positions,
        test_size=0.50,
        random_state=SEED,
        stratify=temp_labels,
    )

    # Select only independent test images
    test_indices = [
        selected_indices[i]
        for i in test_positions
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

    print("Training images:", len(train_positions))
    print("Validation images:", len(val_positions))
    print("Independent test images:", len(test_dataset))

    # --------------------------------------------------
    # 5. LOAD TRAINED MOBILENETV2 MODEL
    # --------------------------------------------------

    print("\nLoading trained MobileNetV2 model...")

    model = models.mobilenet_v2(weights=None)

    model.classifier[1] = torch.nn.Linear(
        model.last_channel,
        len(class_names),
    )

    model_path = MODEL_DIR / "plant_disease_model.pth"

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Trained model not found: {model_path}"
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
    # 6. PREDICT ON INDEPENDENT TEST SET
    # --------------------------------------------------

    y_true = []
    y_pred = []

    print("\nEvaluating test images...")

    with torch.inference_mode():

        for images, original_labels in test_loader:

            images = images.to(device)

            # Convert original dataset labels
            # into the model's selected class labels
            labels = [
                class_names.index(
                    dataset.classes[label.item()]
                )
                for label in original_labels
            ]

            outputs = model(images)

            predictions = (
                outputs.argmax(dim=1)
                .cpu()
                .tolist()
            )

            y_true.extend(labels)
            y_pred.extend(predictions)

    # --------------------------------------------------
    # 7. CALCULATE EVALUATION METRICS
    # --------------------------------------------------

    accuracy = accuracy_score(y_true, y_pred)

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

    # --------------------------------------------------
    # 8. DISPLAY RESULTS
    # --------------------------------------------------

    print("\nIndependent Test Set Evaluation Results")
    print("----------------------------------------")

    print(f"Test images: {len(test_dataset)}")
    print(f"Accuracy: {accuracy:.2%}")

    print("\nPrecision, Recall and F1-score:")
    print(report_text)

    print("\nConfusion Matrix:")
    print(matrix)

    # --------------------------------------------------
    # 9. SAVE EVALUATION RESULTS
    # --------------------------------------------------

    evaluation_results = {
        "evaluation_type": "Independent Test Set",
        "test_images": len(test_dataset),
        "number_of_classes": len(class_names),
        "accuracy": accuracy,
        "classification_report": report_data,
        "confusion_matrix": matrix.tolist(),
    }

    with open(
        MODEL_DIR / "evaluation_results.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            evaluation_results,
            file,
            indent=4,
        )

    # Save confusion matrix separately as CSV
    import csv

    with open(
        MODEL_DIR / "confusion_matrix.csv",
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.writer(file)

        writer.writerow(["Actual / Predicted"] + class_names)

        for class_name, row in zip(class_names, matrix):
            writer.writerow([class_name] + row.tolist())

    print("\nEvaluation files saved successfully.")
    print("Evaluation results:", MODEL_DIR / "evaluation_results.json")
    print("Confusion matrix:", MODEL_DIR / "confusion_matrix.csv")


if __name__ == "__main__":
    main()
