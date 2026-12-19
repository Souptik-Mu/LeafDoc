import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models"

test_path = MODEL_DIR / "training_test_report_v5_clean.json"
history_path = MODEL_DIR / "training_history_v5_clean.json"

with test_path.open("r", encoding="utf-8") as f:
    test = json.load(f)

with history_path.open("r", encoding="utf-8") as f:
    history = json.load(f)

# Validate source data before generating reports.
required_test = [
    "model", "version", "number_of_classes", "class_report",
    "test_accuracy", "test_macro_f1", "test_loss"
]
for key in required_test:
    if key not in test:
        raise ValueError(f"Missing field in test report: {key}")

epochs = len(history["train_loss"])
if not all(len(history[k]) == epochs for k in
           ["val_loss", "val_accuracy", "val_macro_f1", "stage"]):
    raise ValueError("Training history arrays have inconsistent lengths.")

class_metrics = {
    name: values
    for name, values in test["class_report"].items()
    if name not in ("accuracy", "macro avg", "weighted avg")
}
if len(class_metrics) != test["number_of_classes"]:
    raise ValueError("Disease class count does not match expected count.")

best_epoch = min(
    range(epochs), key=lambda i: history["val_loss"][i]
)

stage_counts = {}
for stage in history["stage"]:
    stage_counts[stage] = stage_counts.get(stage, 0) + 1

# 1. Detailed evaluation report
evaluation = {
    "model": test["model"],
    "version": test["version"],
    "evaluation_type": "Independent held-out test evaluation",
    "split_method": test["split_method"],
    "dataset": {
        "original_selected_images": test["original_selected_images"],
        "total_selected_images": test["total_selected_images"],
        "excluded_images": test["excluded_images"],
        "training_images": test["training_images"],
        "validation_images": test["validation_images"],
        "testing_images": test["testing_images"],
        "number_of_classes": test["number_of_classes"]
    },
    "overall_metrics": {
        "test_accuracy": test["test_accuracy"],
        "test_macro_f1": test["test_macro_f1"],
        "test_loss": test["test_loss"],
        "best_validation_loss": test["best_validation_loss"]
    },
    "class_metrics": class_metrics,
    "summary_metrics": {
        key: test["class_report"][key]
        for key in ("accuracy", "macro avg", "weighted avg")
        if key in test["class_report"]
    },
    "training_summary": {
        "total_epochs_recorded": epochs,
        "best_validation_loss_epoch": best_epoch + 1,
        "best_validation_loss": history["val_loss"][best_epoch],
        "best_validation_accuracy": history["val_accuracy"][best_epoch],
        "best_validation_macro_f1": history["val_macro_f1"][best_epoch],
        "epochs_per_stage": stage_counts
    },
    "source_files": [
        "training_test_report_v5_clean.json",
        "training_history_v5_clean.json"
    ]
}

evaluation_path = MODEL_DIR / "evaluation_report_v5_clean.json"
with evaluation_path.open("w", encoding="utf-8") as f:
    json.dump(evaluation, f, indent=4)

# 2. Training metadata
metadata = {
    "model": {
        "architecture": "MobileNetV2",
        "version": test["version"],
        "input_size": test["image_size"],
        "number_of_classes": test["number_of_classes"],
        "checkpoint": "plant_disease_model_v5_clean.pth",
        "class_names_file": "class_names_v5_clean.json"
    },
    "dataset": {
        "name": "PlantVillage segmented dataset",
        "original_selected_images": test["original_selected_images"],
        "selected_images_after_exclusion": test["total_selected_images"],
        "excluded_images": test["excluded_images"],
        "training_images": test["training_images"],
        "validation_images": test["validation_images"],
        "testing_images": test["testing_images"],
        "number_of_classes": test["number_of_classes"],
        "split_method": test["split_method"],
        "split_file": "split_indices_v5_clean.json",
        "exclusion_file": "training/excluded_images_v5.txt"
    },
    "training": {
        "epochs_recorded": epochs,
        "epochs_per_stage": stage_counts,
        "best_validation_loss": test["best_validation_loss"],
        "best_validation_loss_epoch": best_epoch + 1,
        "batch_size": 16,
        "random_seed": 42,
        "device": "CPU",
        "optimizer": "AdamW",
        "loss_function": "Weighted Cross Entropy with label smoothing",
        "label_smoothing": 0.05,
        "stage_1": {
            "description": "Frozen feature extractor; classifier training",
            "epochs_configured": 8,
            "classifier_learning_rate": 0.001
        },
        "stage_2": {
            "description": "Partial fine-tuning of feature extractor",
            "epochs_configured": 15,
            "unfrozen_layers": "model.features[14:]",
            "feature_learning_rate": 0.00001,
            "classifier_learning_rate": 0.0001
        },
        "early_stopping_patience": 5,
        "gradient_clipping": 1.0,
        "scheduler": "ReduceLROnPlateau",
        "batch_normalization": "Evaluation mode during fine-tuning"
    },
    "preprocessing": {
        "resize": [224, 224],
        "normalization": {
            "mean": [0.485, 0.456, 0.406],
            "std": [0.229, 0.224, 0.225]
        },
        "training_augmentation": [
            "RandomResizedCrop(224, scale=(0.85, 1.0))",
            "RandomHorizontalFlip",
            "RandomVerticalFlip",
            "RandomRotation(12)",
            "ColorJitter"
        ]
    },
    "results": {
        "test_accuracy": test["test_accuracy"],
        "test_macro_f1": test["test_macro_f1"],
        "test_loss": test["test_loss"]
    },
    "source_files": [
        "training/train_v5_clean.py",
        "training_test_report_v5_clean.json",
        "training_history_v5_clean.json",
        "split_indices_v5_clean.json"
    ]
}

metadata_path = MODEL_DIR / "training_metadata_v5_clean.json"
with metadata_path.open("w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=4)

print("V5 CLEAN REPORTS CREATED")
print("Evaluation:", evaluation_path)
print("Metadata:", metadata_path)
print("Classes:", len(evaluation["class_metrics"]))
print("Epochs:", epochs)
print("Best validation loss epoch:", best_epoch + 1)
print("Test accuracy:", test["test_accuracy"])
print("Test macro F1:", test["test_macro_f1"])
