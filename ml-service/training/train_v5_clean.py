import json
import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import datasets, models, transforms


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ML_SERVICE_ROOT = PROJECT_ROOT / "ml-service"
DATASET_DIR = PROJECT_ROOT / "dataset" / "plantvillage dataset" / "segmented"
MODEL_DIR = ML_SERVICE_ROOT / "models"
EXCLUDED_PATHS_FILE = ML_SERVICE_ROOT / "training" / "excluded_images_v5.txt"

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
NUM_WORKERS = 2

MODEL_PATH = MODEL_DIR / "plant_disease_model_v5_clean.pth"
CLASS_PATH = MODEL_DIR / "class_names_v5_clean.json"
HISTORY_PATH = MODEL_DIR / "training_history_v5_clean.json"
SPLIT_PATH = MODEL_DIR / "split_indices_v5_clean.json"
TRAINING_REPORT_PATH = MODEL_DIR / "training_test_report_v5_clean.json"
GRAPH_PATH = MODEL_DIR / "training_graph_v5_clean.png"
CONFUSION_PATH = MODEL_DIR / "confusion_matrix_v5_clean.png"


# ==========================================================
# 2. SELECTED DISEASE CLASSES (ORDER MUST MATCH SPLIT)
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

EXPECTED_ORIGINAL_SELECTED = 41656
EXPECTED_CLEAN_SELECTED = 41652
EXPECTED_EXCLUDED = 4
EXPECTED_SPLIT_COUNTS = (29160, 6246, 6246)


# ==========================================================
# 3. REPRODUCIBILITY
# ==========================================================

def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    if torch.backends.cudnn.is_available():
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


# ==========================================================
# 4. IMAGE TRANSFORMS
# ==========================================================

train_transform = transforms.Compose([
    transforms.RandomResizedCrop(IMAGE_SIZE, scale=(0.85, 1.0)),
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

        return self.transform(image), label


# ==========================================================
# 6. LOAD EXCLUDED IMAGE PATHS
# ==========================================================

def load_excluded_paths():
    if not EXCLUDED_PATHS_FILE.is_file():
        raise FileNotFoundError(
            f"Excluded-image list not found: {EXCLUDED_PATHS_FILE}"
        )

    excluded = set()

    for line in EXCLUDED_PATHS_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # The entries in this file are relative to the ml-service folder.
        path = Path(line)
        if not path.is_absolute():
            path = ML_SERVICE_ROOT / path

        excluded.add(path.resolve())

    if len(excluded) != EXPECTED_EXCLUDED:
        raise ValueError(
            f"Expected exactly {EXPECTED_EXCLUDED} excluded paths, "
            f"found {len(excluded)}."
        )

    missing = [path for path in excluded if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "One or more excluded images do not exist:\n"
            + "\n".join(str(path) for path in missing)
        )

    return excluded


# ==========================================================
# 7. EVALUATION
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
            all_predictions.extend(predictions.cpu().numpy().tolist())

    average_loss = total_loss / len(loader.dataset)
    accuracy = accuracy_score(all_labels, all_predictions)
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
# 8. SAVE BEST CHECKPOINT
# ==========================================================

def save_checkpoint(model):
    state = {
        key: value.detach().cpu().clone()
        for key, value in model.state_dict().items()
    }

    temporary_path = MODEL_DIR / "plant_disease_model_v5_clean.tmp"
    torch.save(state, temporary_path)
    temporary_path.replace(MODEL_PATH)


# ==========================================================
# 9. TRAINING STAGE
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
        ) = evaluate(model, val_loader, criterion, device)

        scheduler.step(val_loss)

        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        history["val_accuracy"].append(val_accuracy)
        history["val_macro_f1"].append(val_macro_f1)
        history["stage"].append(stage_name)

        print(
            f"{stage_name} | Epoch {epoch + 1}/{epochs} | "
            f"Train Loss: {train_loss:.4f} | "
            f"Val Loss: {val_loss:.4f} | "
            f"Val Accuracy: {val_accuracy:.2%} | "
            f"Macro F1: {val_macro_f1:.4f}",
            flush=True,
        )

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            save_checkpoint(model)
            patience_counter = 0
            print("Best validation-loss checkpoint updated.", flush=True)
        else:
            patience_counter += 1

        if patience_counter >= PATIENCE:
            print(f"Early stopping activated for {stage_name}.", flush=True)
            break

    return best_val_loss


# ==========================================================
# 10. LOAD AND VALIDATE V5 CLEAN SPLIT
# ==========================================================

def load_v5_clean_split(samples):
    print("\nLoading saved V5 clean dataset split...", flush=True)

    if not SPLIT_PATH.is_file():
        raise FileNotFoundError(f"V5 clean split file not found: {SPLIT_PATH}")

    with open(SPLIT_PATH, "r", encoding="utf-8") as file:
        split_data = json.load(file)

    if split_data.get("method") != "StratifiedGroupKFold_SHA256":
        raise ValueError("Expected SHA-256 group-aware V5 clean split.")

    current_paths = [str(Path(path).resolve()) for path, _ in samples]
    saved_paths = [
        str(Path(path).resolve()) for path in split_data["image_paths"]
    ]

    if current_paths != saved_paths:
        raise ValueError(
            "Dataset paths or ordering do not match V5 clean split."
        )

    if split_data.get("dataset_size") != len(samples):
        raise ValueError("V5 clean split dataset size mismatch.")

    if split_data.get("class_names") != CLASSES:
        raise ValueError("V5 clean split class names do not match.")

    train_indices = np.asarray(split_data["train_indices"], dtype=int)
    val_indices = np.asarray(split_data["validation_indices"], dtype=int)
    test_indices = np.asarray(split_data["test_indices"], dtype=int)

    all_indices = np.concatenate([
        train_indices,
        val_indices,
        test_indices,
    ])

    if len(all_indices) != len(samples):
        raise ValueError("V5 clean split has an incorrect number of indices.")

    if len(np.unique(all_indices)) != len(samples):
        raise ValueError("V5 clean split contains duplicate indices.")

    if not np.array_equal(np.sort(all_indices), np.arange(len(samples))):
        raise ValueError("V5 clean split has missing or invalid indices.")

    train_samples = [samples[i] for i in train_indices]
    val_samples = [samples[i] for i in val_indices]
    test_samples = [samples[i] for i in test_indices]

    actual_counts = (
        len(train_samples),
        len(val_samples),
        len(test_samples),
    )

    if actual_counts != EXPECTED_SPLIT_COUNTS:
        raise ValueError(
            f"Unexpected V5 clean split sizes: {actual_counts}; "
            f"expected {EXPECTED_SPLIT_COUNTS}."
        )

    for split_name, split_samples in (
        ("Training", train_samples),
        ("Validation", val_samples),
        ("Testing", test_samples),
    ):
        labels = [label for _, label in split_samples]
        counts = np.bincount(labels, minlength=len(CLASSES))
        if len(counts) != len(CLASSES) or np.any(counts == 0):
            raise ValueError(f"{split_name} split does not contain all classes.")

    print("\nV5 clean split successfully loaded.", flush=True)
    print("Training:", len(train_samples), flush=True)
    print("Validation:", len(val_samples), flush=True)
    print("Testing:", len(test_samples), flush=True)

    return train_samples, val_samples, test_samples


# ==========================================================
# 11. MAIN TRAINING PIPELINE
# ==========================================================

def main():
    set_seed(SEED)

    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(f"Dataset folder not found: {DATASET_DIR}")

    if MODEL_PATH.exists():
        raise FileExistsError(
            f"V5 checkpoint already exists: {MODEL_PATH}\n"
            "Stop and inspect it before starting a new training run."
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print("\nDevice:", device, flush=True)
    print("Dataset:", DATASET_DIR, flush=True)
    print("Classes:", len(CLASSES), flush=True)
    print("Training version: V5 clean", flush=True)

    excluded_paths = load_excluded_paths()
    print("Confirmed excluded images:", len(excluded_paths), flush=True)

    base_dataset = datasets.ImageFolder(root=str(DATASET_DIR))

    missing_classes = [
        name for name in CLASSES if name not in base_dataset.class_to_idx
    ]
    if missing_classes:
        raise ValueError(f"Missing classes: {missing_classes}")

    class_to_index = {name: index for index, name in enumerate(CLASSES)}

    original_samples = []
    for image_path, original_label in base_dataset.samples:
        class_name = base_dataset.classes[original_label]
        if class_name in class_to_index:
            original_samples.append(
                (str(Path(image_path).resolve()), class_to_index[class_name])
            )

    if len(original_samples) != EXPECTED_ORIGINAL_SELECTED:
        raise ValueError(
            f"Expected {EXPECTED_ORIGINAL_SELECTED} original selected images, "
            f"found {len(original_samples)}."
        )

    samples = [
        (image_path, label)
        for image_path, label in original_samples
        if Path(image_path).resolve() not in excluded_paths
    ]

    print("Original selected images:", len(original_samples), flush=True)
    print("Excluded images:", len(original_samples) - len(samples), flush=True)
    print("Total clean selected images:", len(samples), flush=True)

    if len(samples) != EXPECTED_CLEAN_SELECTED:
        raise ValueError(
            f"Expected {EXPECTED_CLEAN_SELECTED} clean images, found {len(samples)}."
        )

    labels = [label for _, label in samples]
    class_counts = np.bincount(labels, minlength=len(CLASSES))

    print("\nClean class distribution:", flush=True)
    for index, class_name in enumerate(CLASSES):
        print(f"{class_name}: {class_counts[index]} images", flush=True)
        if class_counts[index] < 3:
            raise ValueError(f"Insufficient images for {class_name}")

    train_samples, val_samples, test_samples = load_v5_clean_split(samples)

    train_dataset = PlantDiseaseDataset(train_samples, train_transform)
    val_dataset = PlantDiseaseDataset(val_samples, eval_transform)
    test_dataset = PlantDiseaseDataset(test_samples, eval_transform)

    pin_memory = device.type == "cuda"
    common_loader_options = {
        "num_workers": NUM_WORKERS,
        "pin_memory": pin_memory,
        "persistent_workers": NUM_WORKERS > 0,
        "prefetch_factor": 2,
    }

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        **common_loader_options,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        **common_loader_options,
    )
    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        **common_loader_options,
    )

    # Class weights are calculated from training data only.
    train_labels = [label for _, label in train_samples]
    train_counts = np.bincount(train_labels, minlength=len(CLASSES))

    if np.any(train_counts == 0):
        missing_training_classes = [
            CLASSES[i] for i, count in enumerate(train_counts) if count == 0
        ]
        raise ValueError(
            f"Classes missing from training data: {missing_training_classes}"
        )

    class_weights = (
        len(train_labels) / (len(CLASSES) * train_counts)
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

    print("\nLoading pretrained MobileNetV2...", flush=True)
    weights = models.MobileNet_V2_Weights.DEFAULT
    model = models.mobilenet_v2(weights=weights)
    model.classifier[1] = nn.Linear(model.last_channel, len(CLASSES))
    model = model.to(device)

    history = {
        "train_loss": [],
        "val_loss": [],
        "val_accuracy": [],
        "val_macro_f1": [],
        "stage": [],
    }
    best_val_loss = float("inf")

    # ------------------------------------------------------
    # Stage 1: train classifier head
    # ------------------------------------------------------

    print("\n========== STAGE 1 ==========", flush=True)
    print("Training classifier with frozen backbone.", flush=True)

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

    if not MODEL_PATH.is_file():
        raise RuntimeError(
            "No Stage 1 checkpoint was saved. Cannot safely continue to Stage 2."
        )

    print("\nRestoring best Stage 1 checkpoint...", flush=True)
    best_state = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True,
    )
    model.load_state_dict(best_state)

    # ------------------------------------------------------
    # Stage 2: fine-tune final feature blocks and classifier
    # ------------------------------------------------------

    print("\n========== STAGE 2 ==========", flush=True)
    print("Fine-tuning the last MobileNetV2 feature blocks.", flush=True)

    for parameter in model.features.parameters():
        parameter.requires_grad = False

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
    classifier_parameters = list(model.classifier.parameters())

    optimizer = torch.optim.AdamW(
        [
            {"params": feature_parameters, "lr": STAGE2_FEATURE_LR},
            {"params": classifier_parameters, "lr": STAGE2_CLASSIFIER_LR},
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

    # Load globally best checkpoint.
    print("\nLoading globally best saved checkpoint...", flush=True)
    best_state = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True,
    )
    model.load_state_dict(best_state)
    model.eval()

    # Final test evaluation; test set is not used for model selection.
    print("\n========== FINAL TEST EVALUATION ==========", flush=True)
    (
        test_loss,
        test_accuracy,
        test_macro_f1,
        y_true,
        y_pred,
    ) = evaluate(model, test_loader, criterion, device)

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

    print("\nBest Validation Loss:", f"{best_val_loss:.4f}", flush=True)
    print("Test Accuracy:", f"{test_accuracy:.2%}", flush=True)
    print("Test Macro F1:", f"{test_macro_f1:.4f}", flush=True)
    print("Test Loss:", f"{test_loss:.4f}", flush=True)

    print("\nPer-class evaluation:", flush=True)
    for class_name in CLASSES:
        result = report[class_name]
        print(
            f"{class_name} | "
            f"Precision: {result['precision']:.3f} | "
            f"Recall: {result['recall']:.3f} | "
            f"F1: {result['f1-score']:.3f}",
            flush=True,
        )

    with open(CLASS_PATH, "w", encoding="utf-8") as file:
        json.dump(CLASSES, file, indent=4)

    training_report = {
        "model": "MobileNetV2",
        "version": "5.0.0-clean",
        "split_method": "StratifiedGroupKFold_SHA256",
        "image_size": IMAGE_SIZE,
        "number_of_classes": len(CLASSES),
        "original_selected_images": len(original_samples),
        "total_selected_images": len(samples),
        "excluded_images": len(excluded_paths),
        "training_images": len(train_dataset),
        "validation_images": len(val_dataset),
        "testing_images": len(test_dataset),
        "best_validation_loss": best_val_loss,
        "test_accuracy": test_accuracy,
        "test_macro_f1": test_macro_f1,
        "test_loss": test_loss,
        "class_report": report,
    }

    with open(TRAINING_REPORT_PATH, "w", encoding="utf-8") as file:
        json.dump(training_report, file, indent=4)

    with open(HISTORY_PATH, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=4)

    epochs = range(1, len(history["train_loss"]) + 1)
    plt.figure(figsize=(10, 6))
    plt.plot(epochs, history["train_loss"], label="Training Loss")
    plt.plot(epochs, history["val_loss"], label="Validation Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.title("MobileNetV2 V5 Clean Training and Validation Loss")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(GRAPH_PATH, dpi=300)
    plt.close()

    plt.figure(figsize=(18, 15))
    plt.imshow(matrix, interpolation="nearest")
    plt.title("Plant Disease Classification V5 Clean Confusion Matrix")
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
    plt.savefig(CONFUSION_PATH, dpi=300)
    plt.close()

    print("\n========== V5 CLEAN TRAINING COMPLETED ==========", flush=True)
    print("Best model:", MODEL_PATH, flush=True)
    print("Class names:", CLASS_PATH, flush=True)
    print("Loaded split:", SPLIT_PATH, flush=True)
    print("Training report:", TRAINING_REPORT_PATH, flush=True)
    print("Training history:", HISTORY_PATH, flush=True)
    print("Training graph:", GRAPH_PATH, flush=True)
    print("Confusion matrix:", CONFUSION_PATH, flush=True)


if __name__ == "__main__":
    main()
