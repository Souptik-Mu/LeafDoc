
import json
from pathlib import Path
from collections import Counter

import torch
import torchvision
from torchvision import datasets


# ==================================================
# 1. PROJECT PATHS AND CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"

CLASS_PATH = MODEL_DIR / "class_names_v3.json"
SPLIT_PATH = MODEL_DIR / "split_indices_v3.json"
HISTORY_PATH = MODEL_DIR / "training_history_v3.json"
EVALUATION_PATH = MODEL_DIR / "evaluation_report_v3.json"

OUTPUT_PATH = MODEL_DIR / "training_metadata_v3.json"


# ==================================================
# 2. TRAINING CONFIGURATION
# ==================================================

CONFIG = {
    "architecture": "MobileNetV2",
    "pretrained": True,
    "image_size": 224,
    "batch_size": 16,
    "optimizer": "AdamW",
    "stage1_classifier_learning_rate": 0.001,
    "stage2_feature_learning_rate": 0.00001,
    "stage2_classifier_learning_rate": 0.0001,
    "weight_decay": 0.0001,
    "label_smoothing": 0.05,
    "loss_function": "Weighted CrossEntropyLoss",
    "scheduler": "ReduceLROnPlateau",
    "checkpoint_selection": "Minimum validation loss",
    "early_stopping_monitor": "Validation loss",
    "early_stopping_patience": 5,
    "gradient_clipping_max_norm": 1.0,
    "fine_tuned_feature_blocks": "14 onwards",
    "batch_norm_running_statistics": "Frozen",
}


# ==================================================
# 3. HELPER FUNCTIONS
# ==================================================

def load_json(path):

    if not path.is_file():

        raise FileNotFoundError(
            f"Required file not found: {path}"
        )

    with open(path, "r", encoding="utf-8") as file:

        return json.load(file)


def get_metric(data, possible_keys):

    for key in possible_keys:

        if key in data and data[key] is not None:

            return data[key]

    return None


# ==================================================
# 4. LOAD CLASS NAMES
# ==================================================

class_names = load_json(CLASS_PATH)

if not isinstance(class_names, list) or not class_names:

    raise ValueError("Invalid V3 class names.")

if len(class_names) != len(set(class_names)):

    raise ValueError("Duplicate class names found.")


# ==================================================
# 5. VERIFY DATASET DISTRIBUTION
# ==================================================

if not DATASET_DIR.is_dir():

    raise FileNotFoundError(
        f"Dataset folder not found: {DATASET_DIR}"
    )

dataset = datasets.ImageFolder(
    str(DATASET_DIR)
)

missing_classes = [
    name for name in class_names
    if name not in dataset.class_to_idx
]

if missing_classes:

    raise ValueError(
        f"Missing dataset classes: {missing_classes}"
    )

class_counts = Counter(dataset.targets)

selected_class_counts = {}

for class_name in class_names:

    original_index = dataset.class_to_idx[class_name]

    selected_class_counts[class_name] = (
        class_counts[original_index]
    )

total_images = sum(selected_class_counts.values())


# ==================================================
# 6. VERIFY V3 DATASET SPLIT
# ==================================================

split_data = load_json(SPLIT_PATH)

if split_data.get("method") != "StratifiedGroupKFold_SHA256":

    raise ValueError(
        "Invalid V3 split method. "
        "Expected SHA-256 grouped StratifiedGroupKFold."
    )

train_indices = split_data["train_indices"]
validation_indices = split_data["validation_indices"]
test_indices = split_data["test_indices"]

train_count = len(train_indices)
validation_count = len(validation_indices)
test_count = len(test_indices)

if split_data["dataset_size"] != total_images:

    raise ValueError(
        "Saved V3 split dataset size does not match current dataset."
    )

if train_count + validation_count + test_count != total_images:

    raise ValueError(
        "V3 split counts do not match the selected dataset."
    )

if split_data["class_names"] != class_names:

    raise ValueError(
        "Split class names do not match V3 class names."
    )

all_indices = (
    train_indices
    + validation_indices
    + test_indices
)

if len(all_indices) != len(set(all_indices)):

    raise ValueError(
        "V3 dataset split contains overlapping indices."
    )

if set(all_indices) != set(range(total_images)):

    raise ValueError(
        "V3 split does not cover all selected images."
    )

current_image_paths = [
    str(path)
    for path, label in dataset.samples
    if dataset.classes[label] in class_names
]

if current_image_paths != split_data["image_paths"]:

    raise ValueError(
        "Dataset image paths differ from the saved V3 split."
    )


# ==================================================
# 7. LOAD TRAINING HISTORY
# ==================================================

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
            f"Training history is missing: {key}"
        )

epoch_count = len(history["train_loss"])

for key in required_history_keys:

    if len(history[key]) != epoch_count:

        raise ValueError(
            f"Inconsistent training history: {key}"
        )


# ==================================================
# 8. BEST VALIDATION RESULTS
# ==================================================

best_loss_index = min(
    range(epoch_count),
    key=lambda index: history["val_loss"][index]
)

best_validation_loss = history["val_loss"][best_loss_index]

validation_accuracy = history["val_accuracy"]

best_validation_accuracy = max(validation_accuracy)

accuracy_at_best_loss = (
    validation_accuracy[best_loss_index]
)

best_validation_macro_f1 = max(
    history["val_macro_f1"]
)

best_validation_macro_f1_index = (
    history["val_macro_f1"].index(
        best_validation_macro_f1
    )
)


# ==================================================
# 9. LOAD V3 TEST EVALUATION RESULTS
# ==================================================

evaluation = load_json(EVALUATION_PATH)

classification_report_data = get_metric(
    evaluation,
    ["classification_report", "class_report"]
)

if classification_report_data is None:

    raise ValueError(
        "Evaluation report does not contain a classification report."
    )

macro_results = classification_report_data.get(
    "macro avg",
    {}
)

weighted_results = classification_report_data.get(
    "weighted avg",
    {}
)

accuracy = get_metric(
    evaluation,
    ["accuracy", "test_accuracy"]
)

balanced_accuracy = get_metric(
    evaluation,
    ["balanced_accuracy", "test_balanced_accuracy"]
)

top3_accuracy = get_metric(
    evaluation,
    ["top3_accuracy", "test_top3_accuracy"]
)

mean_confidence = get_metric(
    evaluation,
    ["mean_prediction_confidence"]
)

test_images = get_metric(
    evaluation,
    ["test_images", "testing_images"]
)

if accuracy is None or balanced_accuracy is None or top3_accuracy is None:

    raise ValueError(
        "Evaluation report is missing required accuracy metrics."
    )

if test_images is None:

    raise ValueError(
        "Evaluation report is missing the test image count."
    )

if test_images != test_count:

    raise ValueError(
        "Evaluation test image count does not match saved V3 split."
    )


# ==================================================
# 10. DATASET SPLIT PERCENTAGES
# ==================================================

training_percentage = (
    train_count / total_images * 100
)

validation_percentage = (
    validation_count / total_images * 100
)

testing_percentage = (
    test_count / total_images * 100
)


# ==================================================
# 11. CREATE V3 METADATA
# ==================================================

metadata = {

    "project": "LeafDoc",

    "model_version": "3.0.0",

    "dataset": {
        "name": "PlantVillage Segmented Dataset",
        "source_folder": "dataset/plantvillage dataset/segmented",
        "version": "Not specified",
        "number_of_selected_classes": len(class_names),
        "total_selected_images": total_images,
        "class_distribution": selected_class_counts,
    },

    "dataset_split": {
        "method": split_data["method"],
        "duplicate_handling": (
            "SHA-256 exact duplicate images grouped "
            "into the same split"
        ),
        "training_images": train_count,
        "validation_images": validation_count,
        "testing_images": test_count,
        "training_percentage": round(training_percentage, 2),
        "validation_percentage": round(validation_percentage, 2),
        "testing_percentage": round(testing_percentage, 2),
        "random_seed": split_data.get(
            "seed",
            split_data.get("random_state", 42)
        ),
        "split_file": SPLIT_PATH.name,
    },

    "model": {
        **CONFIG,
        "number_of_classes": len(class_names),
        "epochs_completed": epoch_count,
    },

    "best_validation_results": {
        "best_epoch_by_validation_loss": best_loss_index + 1,
        "best_validation_loss": best_validation_loss,
        "best_validation_accuracy": best_validation_accuracy,
        "validation_accuracy_at_best_loss": accuracy_at_best_loss,
        "best_validation_macro_f1": best_validation_macro_f1,
        "best_macro_f1_epoch": best_validation_macro_f1_index + 1,
    },

    "held_out_test_evaluation": {
        "evaluation_file": EVALUATION_PATH.name,
        "test_images": test_images,
        "accuracy": accuracy,
        "balanced_accuracy": balanced_accuracy,
        "top3_accuracy": top3_accuracy,
        "mean_prediction_confidence": mean_confidence,
        "macro_f1_score": macro_results.get("f1-score"),
        "weighted_f1_score": weighted_results.get("f1-score"),
    },

    "environment": {
        "pytorch_version": torch.__version__,
        "torchvision_version": torchvision.__version__,
    },
}


# ==================================================
# 12. SAVE V3 METADATA
# ==================================================

with open(
    OUTPUT_PATH,
    "w",
    encoding="utf-8",
) as file:

    json.dump(
        metadata,
        file,
        indent=4,
    )

print("\nV3 Training metadata created successfully!")

print("Selected classes:", len(class_names))
print("Total selected images:", total_images)

print("Training images:", train_count)
print("Validation images:", validation_count)
print("Testing images:", test_count)

print("Split method:", split_data["method"])

print("Best validation loss:", best_validation_loss)

print("Metadata saved to:", OUTPUT_PATH)