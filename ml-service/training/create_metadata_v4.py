
import json
from pathlib import Path
from collections import Counter

import torch
import torchvision
from torchvision import datasets


# ======================================================
# PATHS
# ======================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"

CLASS_PATH = MODEL_DIR / "class_names_v4.json"
SPLIT_PATH = MODEL_DIR / "split_indices_v4.json"
HISTORY_PATH = MODEL_DIR / "training_history_v4.json"
EVALUATION_PATH = MODEL_DIR / "evaluation_report_v4.json"

OUTPUT_PATH = MODEL_DIR / "training_metadata_v4.json"


# ======================================================
# MODEL CONFIGURATION
# ======================================================

CONFIG = {
    "architecture": "MobileNetV2",
    "pretrained": True,
    "pretrained_weights": "MobileNet_V2_Weights.DEFAULT",

    "image_size": 224,
    "batch_size": 16,

    "optimizer": "AdamW",

    "stage1_epochs_max": 8,
    "stage2_epochs_max": 15,

    "stage1_classifier_learning_rate": 0.001,
    "stage2_feature_learning_rate": 0.00001,
    "stage2_classifier_learning_rate": 0.0001,

    "weight_decay": 0.0001,
    "label_smoothing": 0.05,

    "loss_function": "Class-weighted CrossEntropyLoss",
    "class_weight_formula": "(N / (C * class_count)) ** 0.5",

    "scheduler": "ReduceLROnPlateau",
    "scheduler_mode": "min",
    "scheduler_factor": 0.5,
    "scheduler_patience": 2,
    "scheduler_min_learning_rate": 0.000001,

    "checkpoint_selection": "Minimum validation loss",
    "early_stopping_monitor": "Validation loss",
    "early_stopping_patience": 5,

    "gradient_clipping_max_norm": 1.0,

    "fine_tuned_feature_blocks": "MobileNetV2 features[14:]",
    "batch_norm_running_statistics": "Frozen",

    "seed": 42,

    "training_augmentation": [
        "RandomResizedCrop(224, scale=(0.85, 1.0))",
        "RandomHorizontalFlip(p=0.5)",
        "RandomVerticalFlip(p=0.2)",
        "RandomRotation(12)",
        "ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10, hue=0.02)",
    ],

    "validation_test_transform": [
        "Resize((224, 224))",
        "ImageNet normalization",
    ],
}


# ======================================================
# HELPER FUNCTIONS
# ======================================================

def load_json(path):
    if not path.exists():
        raise FileNotFoundError(
            f"Required file not found: {path}"
        )

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def get_metric(report, metric_name):
    value = report.get(metric_name)

    if value is None:
        raise ValueError(
            f"Missing metric in evaluation report: {metric_name}"
        )

    return float(value)


# ======================================================
# LOAD CLASS NAMES
# ======================================================

print("\nLoading V4 class names...")

class_names = load_json(CLASS_PATH)

if (
    not isinstance(class_names, list)
    or not class_names
    or len(class_names) != len(set(class_names))
):
    raise ValueError(
        "Invalid or duplicate class names in V4 class file."
    )

print("Total classes:", len(class_names))


# ======================================================
# LOAD DATASET
# ======================================================

print("\nChecking dataset...")

if not DATASET_DIR.exists():
    raise FileNotFoundError(
        f"Dataset directory not found: {DATASET_DIR}"
    )

dataset = datasets.ImageFolder(DATASET_DIR)

class_to_idx = dataset.class_to_idx

missing_classes = [
    name for name in class_names
    if name not in class_to_idx
]

if missing_classes:
    raise ValueError(
        f"Classes missing from dataset: {missing_classes}"
    )

all_class_counts = Counter(dataset.targets)

class_distribution = {
    name: all_class_counts[class_to_idx[name]]
    for name in class_names
}

total_images = sum(class_distribution.values())

print("Selected dataset images:", total_images)


# ======================================================
# LOAD AND VALIDATE SPLIT INFORMATION
# ======================================================

print("\nValidating V4 dataset split...")

split = load_json(SPLIT_PATH)

if split.get("method") != "StratifiedGroupKFold_SHA256":
    raise ValueError("Unexpected V4 split method.")

if split.get("dataset_size") != total_images:
    raise ValueError(
        "Dataset size does not match V4 split metadata."
    )

if split.get("class_names") != class_names:
    raise ValueError(
        "Class names do not match V4 split metadata."
    )

# Select dataset images in the same class order
# used when the V4 split was created.

selected_class_indices = {
    class_to_idx[name] for name in class_names
}

selected_samples = [
    sample
    for sample in dataset.samples
    if sample[1] in selected_class_indices
]

current_image_paths = [
    str(sample[0])  for sample in selected_samples
]

# Load the correct V4 split keys.

train_indices = split.get("train_indices", [])
val_indices = split.get("validation_indices", [])
test_indices = split.get("test_indices", [])

all_indices = (
    train_indices
    + val_indices
    + test_indices
)

# Validate total number of indices.

if len(all_indices) != total_images:
    raise ValueError(
        "Split indices do not cover the complete dataset."
    )

# Check for duplicate or overlapping indices.

if len(set(all_indices)) != len(all_indices):
    raise ValueError(
        "Duplicate or overlapping split indices detected."
    )

# V4 split indices are 1-based.

if set(all_indices) != set(range(total_images)):
    raise ValueError(
        "Split indices are incomplete or out of range."
    )

# Validate image ordering.

if current_image_paths != split.get("image_paths"):
    raise ValueError(
        "Dataset image ordering does not match saved V4 split."
    )

train_count = len(train_indices)
val_count = len(val_indices)
test_count = len(test_indices)

print("Training images:", train_count)
print("Validation images:", val_count)
print("Testing images:", test_count)


# ======================================================
# LOAD TRAINING HISTORY
# ======================================================

print("\nLoading V4 training history...")

history = load_json(HISTORY_PATH)

required_history_keys = [
    "train_loss",
    "val_loss",
    "val_accuracy",
    "val_macro_f1",
    "stage",
]

for key in required_history_keys:
    if key not in history or not history[key]:
        raise ValueError(
            f"Missing or empty training history field: {key}"
        )

history_lengths = {
    len(history[key])
    for key in required_history_keys
}

if len(history_lengths) != 1:
    raise ValueError(
        "Training history arrays have inconsistent lengths."
    )

epochs_completed = len(history["train_loss"])

best_loss_index = history["val_loss"].index(
    min(history["val_loss"])
)

best_val_loss = history["val_loss"][best_loss_index]

best_val_accuracy = history["val_accuracy"][best_loss_index]

max_val_accuracy = max(history["val_accuracy"])

best_val_macro_f1 = max(history["val_macro_f1"])

best_val_macro_f1_epoch = (
    history["val_macro_f1"].index(best_val_macro_f1) + 1
)

print("Completed epochs:", epochs_completed)
print("Best validation loss:", best_val_loss)
print("Best validation accuracy:", best_val_accuracy)


# ======================================================
# LOAD INDEPENDENT TEST EVALUATION
# ======================================================

print("\nLoading V4 evaluation report...")

evaluation = load_json(EVALUATION_PATH)

required_metrics = [
    "accuracy",
    "balanced_accuracy",
    "top3_accuracy",
    "mean_prediction_confidence",
    "test_images",
]

for metric in required_metrics:
    if metric not in evaluation:
        raise ValueError(
            f"Missing evaluation metric: {metric}"
        )

if int(evaluation["test_images"]) != test_count:
    raise ValueError(
        "Evaluation test image count does not match saved split."
    )

classification_report = evaluation.get(
    "classification_report",
    {}
)

macro_avg = classification_report.get("macro avg", {})
weighted_avg = classification_report.get("weighted avg", {})

if not macro_avg or not weighted_avg:
    raise ValueError(
        "Classification report is missing macro or weighted averages."
    )

test_accuracy = get_metric(evaluation, "accuracy")
balanced_accuracy = get_metric(evaluation, "balanced_accuracy")
top3_accuracy = get_metric(evaluation, "top3_accuracy")

mean_confidence = get_metric(
    evaluation,
    "mean_prediction_confidence",
)

macro_f1 = get_metric(macro_avg, "f1-score")
weighted_f1 = get_metric(weighted_avg, "f1-score")


# ======================================================
# BUILD METADATA
# ======================================================

metadata = {
    "project": "LeafDoc",
    "model_version": "4.0.0",

    "dataset": {
        "name": "PlantVillage Segmented Dataset",
        "class_count": len(class_names),
        "total_images": total_images,
        "class_distribution": class_distribution,
    },

    "data_split": {
        "method": split["method"],
        "duplicate_handling": "SHA-256 image grouping",
        "train_images": train_count,
        "validation_images": val_count,
        "test_images": test_count,

        "train_percentage": round(
            train_count / total_images * 100, 2
        ),

        "validation_percentage": round(
            val_count / total_images * 100, 2
        ),

        "test_percentage": round(
            test_count / total_images * 100, 2
        ),

        "seed": split.get("seed", CONFIG["seed"]),
        "split_file": SPLIT_PATH.name,
    },

    "model_configuration": CONFIG,

    "training": {
        "epochs_completed": epochs_completed,
        "stage_history": history["stage"],
        "best_validation_loss": best_val_loss,
        "validation_accuracy_at_best_loss": best_val_accuracy,
        "maximum_validation_accuracy": max_val_accuracy,
        "best_validation_macro_f1": best_val_macro_f1,
        "best_validation_macro_f1_epoch": best_val_macro_f1_epoch,
        "training_history_file": HISTORY_PATH.name,
    },

    "held_out_test_evaluation": {
        "evaluation_file": EVALUATION_PATH.name,
        "test_images": test_count,
        "accuracy": test_accuracy,
        "balanced_accuracy": balanced_accuracy,
        "top3_accuracy": top3_accuracy,
        "mean_prediction_confidence": mean_confidence,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
    },

    "environment": {
        "pytorch_version": torch.__version__,
        "torchvision_version": torchvision.__version__,
        "device_used": "cpu",
    },
}


# ======================================================
# SAVE METADATA
# ======================================================

OUTPUT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True,
)

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(
        metadata,
        file,
        indent=4,
    )

print("\n========== V4 METADATA CREATED ==========")
print("Model version:", metadata["model_version"])
print("Classes:", len(class_names))
print("Dataset images:", total_images)
print("Training images:", train_count)
print("Validation images:", val_count)
print("Test images:", test_count)
print("Test accuracy:", round(test_accuracy * 100, 2), "%")
print("Test macro F1:", round(macro_f1, 4))
print("Saved:", OUTPUT_PATH)
