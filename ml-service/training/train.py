
import json
from pathlib import Path

import torch
import torch.nn as nn
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from sklearn.model_selection import train_test_split


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"


# --------------------------------------------------
# 2. SELECTED DISEASE CLASSES
# --------------------------------------------------

CLASSES = [
    # Tomato - 10 classes
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___healthy",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",

    # Potato - 3 classes
    "Potato___Early_blight",
    "Potato___healthy",
    "Potato___Late_blight",

    # Bell Pepper - 2 classes
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",

    # Apple - 4 classes
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",

    # Peach - 2 classes
    "Peach___Bacterial_spot",
    "Peach___healthy",

    # Soybean - 1 class
    "Soybean___healthy",

    # Orange - 1 class
    "Orange___Haunglongbing_(Citrus_greening)",
]


IMAGE_SIZE = 224
BATCH_SIZE = 16
EPOCHS = 5
SEED = 42


# --------------------------------------------------
# 3. TRAINING FUNCTION
# --------------------------------------------------

def main():

    torch.manual_seed(SEED)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)

    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(
            f"Dataset folder not found: {DATASET_DIR}"
        )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("Using device:", device)
    print("Dataset path:", DATASET_DIR)
    print("Loading dataset...")

    # --------------------------------------------------
    # 4. IMAGE TRANSFORMS
    # --------------------------------------------------

    train_transform = transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225],
        ),
    ])

    val_transform = transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225],
        ),
    ])

    train_full_dataset = datasets.ImageFolder(
        root=str(DATASET_DIR),
        transform=train_transform,
    )

    val_full_dataset = datasets.ImageFolder(
        root=str(DATASET_DIR),
        transform=val_transform,
    )

    # --------------------------------------------------
    # 5. CHECK SELECTED CLASSES
    # --------------------------------------------------

    missing_classes = [
        name for name in CLASSES
        if name not in train_full_dataset.class_to_idx
    ]

    if missing_classes:
        raise ValueError(
            f"Missing dataset classes: {missing_classes}"
        )

    class_to_new_index = {
        class_name: index
        for index, class_name in enumerate(CLASSES)
    }

    # Select images belonging to the 23 classes
    selected_indices = [
        index
        for index, (_, original_label) in enumerate(
            train_full_dataset.samples
        )
        if train_full_dataset.classes[original_label]
        in class_to_new_index
    ]

    # Convert original labels into selected class labels
    selected_labels = [
        class_to_new_index[
            train_full_dataset.classes[
                train_full_dataset.samples[index][1]
            ]
        ]
        for index in selected_indices
    ]

    print("Selected crops: 7")
    print("Selected classes:", len(CLASSES))
    print("Selected images:", len(selected_indices))

    # Check class distribution
    class_counts = {
        class_name: selected_labels.count(index)
        for index, class_name in enumerate(CLASSES)
    }

    for class_name, count in class_counts.items():

        print(f"{class_name}: {count} images")

        if count < 2:
            raise ValueError(
                f"Not enough images for class: {class_name}"
            )

    # --------------------------------------------------
    # 6. STRATIFIED 70/15/15 DATASET SPLIT
    # --------------------------------------------------

    all_indices = list(range(len(selected_indices)))

    # 70% training and 30% temporary data
    train_indices, temp_indices = train_test_split(
        all_indices,
        test_size=0.30,
        random_state=SEED,
        stratify=selected_labels,
    )

    # Split temporary data into 15% validation and 15% testing
    temp_labels = [
        selected_labels[index]
        for index in temp_indices
    ]

    val_indices, test_indices = train_test_split(
        temp_indices,
        test_size=0.50,
        random_state=SEED,
        stratify=temp_labels,
    )

    print("\nDataset split completed.")

    # --------------------------------------------------
    # 7. CUSTOM DATASET
    # --------------------------------------------------

    class PlantDiseaseDataset(torch.utils.data.Dataset):

        def __init__(self, indices, source_dataset):
            self.indices = indices
            self.source_dataset = source_dataset

        def __len__(self):
            return len(self.indices)

        def __getitem__(self, item):

            selected_position = self.indices[item]

            original_index = selected_indices[
                selected_position
            ]

            image, _ = self.source_dataset[original_index]

            label = selected_labels[selected_position]

            return image, label

    train_dataset = PlantDiseaseDataset(
        train_indices,
        train_full_dataset,
    )

    val_dataset = PlantDiseaseDataset(
        val_indices,
        val_full_dataset,
    )

    test_dataset = PlantDiseaseDataset(
        test_indices,
        val_full_dataset,
    )

    # --------------------------------------------------
    # 8. DATA LOADERS
    # --------------------------------------------------

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    print("\nTraining images:", len(train_dataset))
    print("Validation images:", len(val_dataset))
    print("Testing images:", len(test_dataset))

    # Save class labels before training
    with open(
        MODEL_DIR / "class_names.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(CLASSES, file, indent=4)

    # --------------------------------------------------
    # 9. LOAD MOBILENETV2
    # --------------------------------------------------

    print("\nLoading pretrained MobileNetV2...")

    weights = models.MobileNet_V2_Weights.DEFAULT

    model = models.mobilenet_v2(weights=weights)

    # Freeze pretrained feature extraction layers
    for parameter in model.features.parameters():
        parameter.requires_grad = False

    # Replace classifier with 23 output classes
    model.classifier[1] = nn.Linear(
        model.last_channel,
        len(CLASSES),
    )

    model = model.to(device)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.classifier.parameters(),
        lr=0.001,
    )

    # --------------------------------------------------
    # 10. TRAIN AND VALIDATE
    # --------------------------------------------------

    best_accuracy = -1.0

    history = {
        "train_loss": [],
        "val_loss": [],
        "val_accuracy": [],
    }

    for epoch in range(EPOCHS):

        # ---------------- TRAINING ----------------

        model.train()

        total_loss = 0.0

        for images, labels in train_loader:

            images = images.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()

            outputs = model(images)

            loss = criterion(outputs, labels)

            loss.backward()

            optimizer.step()

            total_loss += loss.item() * images.size(0)

        average_loss = total_loss / len(train_dataset)

        # ---------------- VALIDATION ----------------

        model.eval()

        correct = 0
        total = 0
        total_val_loss = 0.0

        with torch.inference_mode():

            for images, labels in val_loader:

                images = images.to(device)
                labels = labels.to(device)

                outputs = model(images)

                predictions = outputs.argmax(dim=1)

                val_loss = criterion(outputs, labels)

                total_val_loss += (
                    val_loss.item() * images.size(0)
                )

                correct += (
                    predictions == labels
                ).sum().item()

                total += labels.size(0)

        accuracy = correct / total if total else 0.0

        average_val_loss = (
            total_val_loss / len(val_dataset)
        )

        # Store epoch results
        history["train_loss"].append(average_loss)
        history["val_loss"].append(average_val_loss)
        history["val_accuracy"].append(accuracy)

        print(
            f"Epoch {epoch + 1}/{EPOCHS} | "
            f"Training Loss: {average_loss:.4f} | "
            f"Validation Loss: {average_val_loss:.4f} | "
            f"Validation Accuracy: {accuracy:.2%}"
        )

        # Save the best model using validation accuracy
        if accuracy > best_accuracy:

            best_accuracy = accuracy

            torch.save(
                model.state_dict(),
                MODEL_DIR / "plant_disease_model.pth",
            )

    # --------------------------------------------------
    # 11. SAVE TRAINING HISTORY
    # --------------------------------------------------

    with open(
        MODEL_DIR / "training_history.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(history, file, indent=4)

    # --------------------------------------------------
    # 12. GENERATE LOSS GRAPH
    # --------------------------------------------------

    epochs = range(1, EPOCHS + 1)

    plt.figure(figsize=(8, 5))

    plt.plot(
        epochs,
        history["train_loss"],
        label="Training Loss",
    )

    plt.plot(
        epochs,
        history["val_loss"],
        label="Validation Loss",
    )

    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.title("Training and Validation Loss")

    plt.xticks(list(epochs))

    plt.legend()
    plt.grid(True)

    plt.savefig(
        MODEL_DIR / "loss_graph.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    # --------------------------------------------------
    # 13. FINAL TEST SET EVALUATION
    # --------------------------------------------------

    print("\nEvaluating best model on independent test set...")

    best_state = torch.load(
        MODEL_DIR / "plant_disease_model.pth",
        map_location=device,
        weights_only=True,
    )

    model.load_state_dict(best_state)
    model.eval()

    test_correct = 0
    test_total = 0

    with torch.inference_mode():

        for images, labels in test_loader:

            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)

            predictions = outputs.argmax(dim=1)

            test_correct += (
                predictions == labels
            ).sum().item()

            test_total += labels.size(0)

    test_accuracy = (
        test_correct / test_total
        if test_total else 0.0
    )

    print("\nFinal Evaluation Results")
    print("------------------------")

    print(
        "Best Validation Accuracy:",
        f"{best_accuracy:.2%}",
    )

    print(
        "Independent Test Accuracy:",
        f"{test_accuracy:.2%}",
    )

    # --------------------------------------------------
    # 14. TRAINING COMPLETED
    # --------------------------------------------------

    print("\nTraining completed successfully.")

    print(
        "Model saved to:",
        MODEL_DIR / "plant_disease_model.pth",
    )

    print(
        "Class names saved to:",
        MODEL_DIR / "class_names.json",
    )

    print(
        "Training history saved to:",
        MODEL_DIR / "training_history.json",
    )

    print(
        "Loss graph saved to:",
        MODEL_DIR / "loss_graph.png",
    )


if __name__ == "__main__":
    main()
