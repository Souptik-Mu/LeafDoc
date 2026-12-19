
import json
import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import datasets, transforms, models

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_SIZE = 224
BATCH_SIZE = 16
SEED = 42

STAGE1_EPOCHS = 8
STAGE2_EPOCHS = 15

STAGE1_LR = 0.001
STAGE2_FEATURE_LR = 0.00001
STAGE2_CLASSIFIER_LR = 0.0001

WEIGHT_DECAY = 0.0001
LABEL_SMOOTHING = 0.05
PATIENCE = 5
GRADIENT_CLIP_VALUE = 1.0

# V4 OUTPUT FILES
MODEL_PATH = MODEL_DIR / "plant_disease_model_v4.pth"
CLASS_PATH = MODEL_DIR / "class_names_v4.json"
HISTORY_PATH = MODEL_DIR / "training_history_v4.json"

# New duplicate-safe split for the updated 30-class dataset.
SPLIT_PATH = MODEL_DIR / "split_indices_v4.json"

TRAINING_REPORT_PATH = (
    MODEL_DIR / "training_test_report_v4.json"
)

GRAPH_PATH = MODEL_DIR / "training_graph_v4.png"
CONFUSION_PATH = MODEL_DIR / "confusion_matrix_v4.png"
# ==========================================================
# 2. SELECTED DISEASE CLASSES
# ==========================================================

CLASSES = [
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

    "Potato___Early_blight",
    "Potato___healthy",
    "Potato___Late_blight",

    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",

    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",

    "Peach___Bacterial_spot",
    "Peach___healthy",

    "Cherry_(including_sour)___healthy",
    "Cherry_(including_sour)___Powdery_mildew",

    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___healthy",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",

    "Strawberry___healthy",
    "Strawberry___Leaf_scorch",

    "Orange___Haunglongbing_(Citrus_greening)",
]

# ==========================================================
# 3. REPRODUCIBILITY
# ==========================================================

def set_seed(seed):

    random.seed(seed)
    np.random.seed(seed)

    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


# ==========================================================
# 4. IMAGE TRANSFORMS
# ==========================================================

train_transform = transforms.Compose([

    transforms.RandomResizedCrop(
        IMAGE_SIZE,
        scale=(0.85, 1.0),
    ),

    transforms.RandomHorizontalFlip(p=0.5),

    transforms.RandomVerticalFlip(p=0.2),

    transforms.RandomRotation(degrees=12),

    transforms.ColorJitter(
        brightness=0.15,
        contrast=0.15,
        saturation=0.10,
        hue=0.02,
    ),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
    ),
])


eval_transform = transforms.Compose([

    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
    ),
])


# ==========================================================
# 5. CUSTOM DATASET
# ==========================================================

class PlantDiseaseDataset(Dataset):

    def __init__(self, samples, transform):

        self.samples = samples
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):

        image_path, label = self.samples[index]

        with Image.open(image_path) as image:
            image = image.convert("RGB")

        image = self.transform(image)

        return image, label


# ==========================================================
# 6. EVALUATION FUNCTION
# ==========================================================

def evaluate(model, loader, criterion, device):

    model.eval()

    all_labels = []
    all_predictions = []

    total_loss = 0.0

    with torch.inference_mode():

        for images, labels in loader:

            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)

            loss = criterion(outputs, labels)

            predictions = outputs.argmax(dim=1)

            total_loss += loss.item() * images.size(0)

            all_labels.extend(labels.cpu().numpy().tolist())

            all_predictions.extend(
                predictions.cpu().numpy().tolist()
            )

    average_loss = total_loss / len(loader.dataset)

    accuracy = accuracy_score(
        all_labels,
        all_predictions,
    )

    macro_f1 = f1_score(
        all_labels,
        all_predictions,
        average="macro",
        zero_division=0,
    )

    return (
        average_loss,
        accuracy,
        macro_f1,
        all_labels,
        all_predictions,
    )


# ==========================================================
# 7. SAVE BEST CHECKPOINT
# ==========================================================

def save_checkpoint(model):

    state = {
        key: value.detach().cpu().clone()
        for key, value in model.state_dict().items()
    }

    temporary_path = MODEL_PATH.with_suffix(".tmp")

    torch.save(state, temporary_path)

    temporary_path.replace(MODEL_PATH)


# ==========================================================
# 8. TRAINING FUNCTION
# ==========================================================

def train_stage(
    model,
    train_loader,
    val_loader,
    criterion,
    optimizer,
    scheduler,
    device,
    epochs,
    stage_name,
    history,
    best_val_loss,
):

    patience_counter = 0

    for epoch in range(epochs):

        model.train()

        # Keep pretrained BatchNorm running statistics fixed.
        for module in model.modules():

            if isinstance(module, nn.BatchNorm2d):
                module.eval()

        total_loss = 0.0

        for images, labels in train_loader:

            images = images.to(device)
            labels = labels.to(device)

            optimizer.zero_grad(set_to_none=True)

            outputs = model(images)

            loss = criterion(outputs, labels)

            loss.backward()

            torch.nn.utils.clip_grad_norm_(
                model.parameters(),
                max_norm=GRADIENT_CLIP_VALUE,
            )

            optimizer.step()

            total_loss += loss.item() * images.size(0)

        train_loss = total_loss / len(train_loader.dataset)

        (
            val_loss,
            val_accuracy,
            val_macro_f1,
            _,
            _,
        ) = evaluate(
            model,
            val_loader,
            criterion,
            device,
        )

        scheduler.step(val_loss)

        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        history["val_accuracy"].append(val_accuracy)
        history["val_macro_f1"].append(val_macro_f1)
        history["stage"].append(stage_name)

        print(
            f"{stage_name} | "
            f"Epoch {epoch + 1}/{epochs} | "
            f"Train Loss: {train_loss:.4f} | "
            f"Val Loss: {val_loss:.4f} | "
            f"Val Accuracy: {val_accuracy:.2%} | "
            f"Macro F1: {val_macro_f1:.4f}"
        )

        # Select checkpoint using validation loss.
        if val_loss < best_val_loss:

            best_val_loss = val_loss

            save_checkpoint(model)

            patience_counter = 0

            print("Best validation-loss checkpoint updated.")

        else:

            patience_counter += 1

        if patience_counter >= PATIENCE:

            print(
                f"Early stopping activated for {stage_name}."
            )

            break

    return best_val_loss
# ==========================================================
# 9. LOAD AND VALIDATE V4 SPLIT
# ==========================================================

def load_v4_split(samples):

    print("\nLoading saved V4 dataset split...")

    if not SPLIT_PATH.is_file():
        raise FileNotFoundError(
            f"V4 split file not found: {SPLIT_PATH}"
        )

    with open(SPLIT_PATH, "r", encoding="utf-8") as file:
        split_data = json.load(file)

    if split_data.get("method") != "StratifiedGroupKFold_SHA256":
        raise ValueError(
            "Expected SHA-256 group-aware V4 split."
        )

    current_paths = [
        str(path) for path, _ in samples
    ]

    if current_paths != split_data["image_paths"]:
        raise ValueError(
            "Dataset paths or ordering do not match V4 split."
        )

    if split_data["dataset_size"] != len(samples):
        raise ValueError("V4 split dataset size mismatch.")

    if split_data["class_names"] != CLASSES:
        raise ValueError("V4 split class names do not match.")

    train_indices = np.array(
        split_data["train_indices"], dtype=int
    )

    val_indices = np.array(
        split_data["validation_indices"], dtype=int
    )

    test_indices = np.array(
        split_data["test_indices"], dtype=int
    )

    all_indices = np.concatenate([
        train_indices,
        val_indices,
        test_indices,
    ])

    if len(all_indices) != len(samples):
        raise ValueError("V4 split has an incorrect number of indices.")

    if len(set(all_indices.tolist())) != len(samples):
        raise ValueError("V4 split contains duplicate indices.")

    if set(all_indices.tolist()) != set(range(len(samples))):
        raise ValueError("V4 split is missing dataset indices.")

    train_samples = [
        samples[i] for i in train_indices
    ]

    val_samples = [
        samples[i] for i in val_indices
    ]

    test_samples = [
        samples[i] for i in test_indices
    ]

    print("\nV4 split successfully loaded.")
    print("Training:", len(train_samples))
    print("Validation:", len(val_samples))
    print("Testing:", len(test_samples))

    return train_samples, val_samples, test_samples
# ==========================================================
# 10. MAIN TRAINING PIPELINE
# ==========================================================

def main():

    set_seed(SEED)

    if not DATASET_DIR.is_dir():

        raise FileNotFoundError(
            f"Dataset folder not found: {DATASET_DIR}"
        )

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("\nDevice:", device)
    print("Dataset:", DATASET_DIR)
    print("Classes:", len(CLASSES))
    print("Training version: V4")

    # ------------------------------------------------------
    # LOAD DATASET
    # ------------------------------------------------------

    base_dataset = datasets.ImageFolder(
        root=str(DATASET_DIR)
    )

    missing_classes = [
        name for name in CLASSES
        if name not in base_dataset.class_to_idx
    ]

    if missing_classes:

        raise ValueError(
            f"Missing classes: {missing_classes}"
        )

    class_to_index = {
        name: index
        for index, name in enumerate(CLASSES)
    }

    samples = []

    for image_path, original_label in base_dataset.samples:

        class_name = base_dataset.classes[original_label]

        if class_name in class_to_index:

            samples.append((
                image_path,
                class_to_index[class_name],
            ))

    labels = [label for _, label in samples]

    print("\nTotal selected images:", len(samples))

    if not samples:

        raise ValueError(
            "No selected dataset images found."
        )

    # ------------------------------------------------------
    # CLASS DISTRIBUTION
    # ------------------------------------------------------

    class_counts = np.bincount(
        labels,
        minlength=len(CLASSES),
    )

    for index, class_name in enumerate(CLASSES):

        print(
            f"{class_name}: {class_counts[index]} images"
        )

        if class_counts[index] < 3:

            raise ValueError(
                f"Insufficient images for {class_name}"
            )

    # ------------------------------------------------------
    # LOAD SAVED V4 SPLIT
    # ------------------------------------------------------

    (
        train_samples,
        val_samples,
        test_samples,
    ) = load_v4_split(samples)

    # ------------------------------------------------------
    # DATA LOADERS
    # ------------------------------------------------------

    train_dataset = PlantDiseaseDataset(
        train_samples,
        train_transform,
    )

    val_dataset = PlantDiseaseDataset(
        val_samples,
        eval_transform,
    )

    test_dataset = PlantDiseaseDataset(
        test_samples,
        eval_transform,
    )

    pin_memory = device.type == "cuda"

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=2,
        pin_memory=pin_memory,
        persistent_workers=True,
        prefetch_factor=2,
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=2,
        pin_memory=pin_memory,
        persistent_workers=True,
        prefetch_factor=2,
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=2,
        pin_memory=pin_memory,
        persistent_workers=True,
        prefetch_factor=2,
    )

    # ------------------------------------------------------
    # CLASS WEIGHTED LOSS
    # ------------------------------------------------------


    train_labels = [
        label for _, label in train_samples
    ]

    train_counts = np.bincount(
        train_labels,
        minlength=len(CLASSES),
    )

    # Verify that every class has training samples
    if np.any(train_counts == 0):
        missing_classes = [
            CLASSES[i]
            for i, count in enumerate(train_counts)
            if count == 0
        ]

        raise ValueError(
            f"Classes missing from training data: {missing_classes}"
        )

    # Calculate class weights
    class_weights = (
        len(train_labels) /
        (len(CLASSES) * train_counts)
    ) ** 0.5

    class_weights = torch.tensor(
        class_weights,
        dtype=torch.float32,
        device=device,
    )

    criterion = nn.CrossEntropyLoss(
        weight=class_weights,
        label_smoothing=LABEL_SMOOTHING,
    )


    # ------------------------------------------------------
    # LOAD MOBILENETV2
    # ------------------------------------------------------

    print("\nLoading pretrained MobileNetV2...")

    weights = models.MobileNet_V2_Weights.DEFAULT

    model = models.mobilenet_v2(
        weights=weights
    )

    model.classifier[1] = nn.Linear(
        model.last_channel,
        len(CLASSES),
    )

    model = model.to(device)

    # ------------------------------------------------------
    # TRAINING HISTORY
    # ------------------------------------------------------

    history = {
        "train_loss": [],
        "val_loss": [],
        "val_accuracy": [],
        "val_macro_f1": [],
        "stage": [],
    }

    best_val_loss = float("inf")

    # ======================================================
    # STAGE 1: TRAIN CLASSIFIER HEAD
    # ======================================================

    print("\n========== STAGE 1 ==========")
    print("Training classifier with frozen backbone.")

    for parameter in model.features.parameters():
        parameter.requires_grad = False

    for parameter in model.classifier.parameters():
        parameter.requires_grad = True

    optimizer = torch.optim.AdamW(
        model.classifier.parameters(),
        lr=STAGE1_LR,
        weight_decay=WEIGHT_DECAY,
    )

    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer,
        mode="min",
        factor=0.5,
        patience=2,
        min_lr=0.000001,
    )

    best_val_loss = train_stage(
        model,
        train_loader,
        val_loader,
        criterion,
        optimizer,
        scheduler,
        device,
        STAGE1_EPOCHS,
        "Stage 1",
        history,
        best_val_loss,
    )

    # Restore the best Stage 1 checkpoint before fine-tuning.

    print("\nRestoring best Stage 1 checkpoint...")

    best_state = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True,
    )

    model.load_state_dict(best_state)

    # ======================================================
    # STAGE 2: FINE-TUNE LAST FEATURE BLOCKS
    # ======================================================

    print("\n========== STAGE 2 ==========")
    print("Fine-tuning the last MobileNetV2 feature blocks.")

    for parameter in model.features.parameters():
        parameter.requires_grad = False

    # Unfreeze the final feature blocks.

    for block in model.features[14:]:

        for parameter in block.parameters():
            parameter.requires_grad = True

    for parameter in model.classifier.parameters():
        parameter.requires_grad = True

    feature_parameters = [
        parameter
        for parameter in model.features.parameters()
        if parameter.requires_grad
    ]

    classifier_parameters = list(
        model.classifier.parameters()
    )

    optimizer = torch.optim.AdamW(
        [
            {
                "params": feature_parameters,
                "lr": STAGE2_FEATURE_LR,
            },
            {
                "params": classifier_parameters,
                "lr": STAGE2_CLASSIFIER_LR,
            },
        ],
        weight_decay=WEIGHT_DECAY,
    )

    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer,
        mode="min",
        factor=0.5,
        patience=2,
        min_lr=0.000001,
    )

    best_val_loss = train_stage(
        model,
        train_loader,
        val_loader,
        criterion,
        optimizer,
        scheduler,
        device,
        STAGE2_EPOCHS,
        "Stage 2",
        history,
        best_val_loss,
    )

    # ======================================================
    # LOAD GLOBALLY BEST CHECKPOINT
    # ======================================================

    print("\nLoading globally best saved checkpoint...")

    best_state = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True,
    )

    model.load_state_dict(best_state)
    model.eval()

    # ======================================================
    # FINAL TEST EVALUATION
    # ======================================================

    print("\n========== FINAL TEST EVALUATION ==========")

    (
        test_loss,
        test_accuracy,
        test_macro_f1,
        y_true,
        y_pred,
    ) = evaluate(
        model,
        test_loader,
        criterion,
        device,
    )

    report = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(CLASSES))),
        target_names=CLASSES,
        output_dict=True,
        zero_division=0,
    )

    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=list(range(len(CLASSES))),
    )

    print("\nBest Validation Loss:", f"{best_val_loss:.4f}")
    print("Test Accuracy:", f"{test_accuracy:.2%}")
    print("Test Macro F1:", f"{test_macro_f1:.4f}")
    print("Test Loss:", f"{test_loss:.4f}")

    print("\nPer-class evaluation:")

    for class_name in CLASSES:

        result = report[class_name]

        print(
            f"{class_name} | "
            f"Precision: {result['precision']:.3f} | "
            f"Recall: {result['recall']:.3f} | "
            f"F1: {result['f1-score']:.3f}"
        )

    # ------------------------------------------------------
    # SAVE CLASS NAMES
    # ------------------------------------------------------

    with open(
        CLASS_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            CLASSES,
            file,
            indent=4,
        )

    # ------------------------------------------------------
    # SAVE TRAINING TEST REPORT
    # ------------------------------------------------------

    training_report = {
        "model": "MobileNetV2",
        "version": "4.0.0",
        "split_method": "StratifiedGroupKFold_SHA256",
        "image_size": IMAGE_SIZE,
        "number_of_classes": len(CLASSES),
        "training_images": len(train_dataset),
        "validation_images": len(val_dataset),
        "testing_images": len(test_dataset),
        "best_validation_loss": best_val_loss,
        "test_accuracy": test_accuracy,
        "test_macro_f1": test_macro_f1,
        "test_loss": test_loss,
        "class_report": report,
    }

    with open(
        TRAINING_REPORT_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            training_report,
            file,
            indent=4,
        )

    # ------------------------------------------------------
    # SAVE TRAINING HISTORY
    # ------------------------------------------------------

    with open(
        HISTORY_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            history,
            file,
            indent=4,
        )

    # ------------------------------------------------------
    # TRAINING GRAPH
    # ------------------------------------------------------

    epochs = range(
        1,
        len(history["train_loss"]) + 1,
    )

    plt.figure(figsize=(10, 6))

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

    plt.title(
        "MobileNetV2 V4 Training and Validation Loss"
    )

    plt.legend()
    plt.grid(True)

    plt.tight_layout()

    plt.savefig(
        GRAPH_PATH,
        dpi=300,
    )

    plt.close()

    # ------------------------------------------------------
    # CONFUSION MATRIX
    # ------------------------------------------------------

    plt.figure(figsize=(18, 15))

    plt.imshow(
        matrix,
        interpolation="nearest",
    )

    plt.title(
        "Plant Disease Classification V4 Confusion Matrix"
    )

    plt.colorbar()

    plt.xticks(
        range(len(CLASSES)),
        CLASSES,
        rotation=90,
        fontsize=7,
    )

    plt.yticks(
        range(len(CLASSES)),
        CLASSES,
        fontsize=7,
    )

    plt.xlabel("Predicted Class")
    plt.ylabel("Actual Class")

    plt.tight_layout()

    plt.savefig(
        CONFUSION_PATH,
        dpi=300,
    )

    plt.close()

    # ------------------------------------------------------
    # COMPLETION
    # ------------------------------------------------------

    print("\n========== V4 TRAINING COMPLETED ==========")

    print("Best model:", MODEL_PATH)
    print("Class names:", CLASS_PATH)
    print("Loaded split:", SPLIT_PATH)
    print("Training report:", TRAINING_REPORT_PATH)
    print("Training history:", HISTORY_PATH)
    print("Training graph:", GRAPH_PATH)
    print("Confusion matrix:", CONFUSION_PATH)


if __name__ == "__main__":
    main()
