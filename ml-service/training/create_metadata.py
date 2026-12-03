
import json
from pathlib import Path
from collections import Counter

from torchvision import datasets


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
# 2. LOAD EXISTING CLASS NAMES
# --------------------------------------------------

with open(
    MODEL_DIR / "class_names.json",
    "r",
    encoding="utf-8",
) as file:
    class_names = json.load(file)


# --------------------------------------------------
# 3. READ DATASET CLASS DISTRIBUTION
# --------------------------------------------------

dataset = datasets.ImageFolder(str(DATASET_DIR))

class_counts = Counter(dataset.targets)

selected_class_counts = {}

for class_name in class_names:

    original_index = dataset.class_to_idx[class_name]

    selected_class_counts[class_name] = (
        class_counts[original_index]
    )

total_images = sum(selected_class_counts.values())


# --------------------------------------------------
# 4. READ TRAINING HISTORY
# --------------------------------------------------

with open(
    MODEL_DIR / "training_history.json",
    "r",
    encoding="utf-8",
) as file:
    history = json.load(file)

best_validation_accuracy = max(
    history["val_accuracy"]
)


# --------------------------------------------------
# 5. READ EVALUATION RESULTS
# --------------------------------------------------

with open(
    MODEL_DIR / "evaluation_results.json",
    "r",
    encoding="utf-8",
) as file:
    evaluation = json.load(file)


# --------------------------------------------------
# 6. CREATE TRAINING METADATA
# --------------------------------------------------

metadata = {

    "dataset": {
        "name": "PlantVillage Segmented Dataset",
        "source_folder": "dataset/plantvillage dataset/segmented",
        "version": "Not specified in available dataset information",
        "number_of_selected_classes": len(class_names),
        "total_selected_images": total_images,
        "class_distribution": selected_class_counts
    },

    "dataset_split": {
        "training_images": 27448,
        "validation_images": 5882,
        "testing_images": 5882,
        "training_percentage": 70,
        "validation_percentage": 15,
        "testing_percentage": 15,
        "random_seed": 42,
        "stratified": True
    },

    "model": {
        "architecture": "MobileNetV2",
        "pretrained": True,
        "image_size": 224,
        "number_of_classes": len(class_names),
        "batch_size": 16,
        "epochs": len(history["train_loss"]),
        "optimizer": "Adam",
        "learning_rate": 0.001,
        "loss_function": "CrossEntropyLoss"
    },

    "results": {
        "best_validation_accuracy": best_validation_accuracy,
        "independent_test_accuracy": evaluation["accuracy"],
        "macro_f1_score": evaluation["classification_report"]["macro avg"]["f1-score"],
        "weighted_f1_score": evaluation["classification_report"]["weighted avg"]["f1-score"]
    }
}


# --------------------------------------------------
# 7. SAVE METADATA
# --------------------------------------------------

output_path = MODEL_DIR / "training_metadata.json"

with open(
    output_path,
    "w",
    encoding="utf-8",
) as file:
    json.dump(metadata, file, indent=4)

print("Training metadata created successfully!")
print("Selected classes:", len(class_names))
print("Total selected images:", total_images)
print("Metadata saved to:", output_path)
