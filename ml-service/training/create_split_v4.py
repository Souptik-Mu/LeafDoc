
import json
import hashlib
from pathlib import Path
from collections import Counter, defaultdict

import numpy as np
from torchvision import datasets
from sklearn.model_selection import StratifiedGroupKFold


# ==================================================
# 1. PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_SPLIT = MODEL_DIR / "split_indices_v4.json"


# ==================================================
# 2. SELECTED CLASSES
# ==================================================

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


SEED = 42
N_SPLITS = 20


# ==================================================
# 3. MAIN
# ==================================================

def main():

    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(DATASET_DIR)

    print("Loading segmented dataset...")

    dataset = datasets.ImageFolder(
        root=str(DATASET_DIR)
    )

    missing_classes = [
        name for name in CLASSES
        if name not in dataset.class_to_idx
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

    for image_path, original_label in dataset.samples:

        class_name = dataset.classes[original_label]

        if class_name in class_to_index:
            samples.append((
                str(image_path),
                class_to_index[class_name]
            ))

    if not samples:
        raise ValueError("No selected images found.")

    paths = [path for path, _ in samples]
    labels = np.array(
        [label for _, label in samples],
        dtype=int
    )

    print("Selected classes:", len(CLASSES))
    print("Selected images:", len(samples))

    counts = Counter(labels)

    for index, class_name in enumerate(CLASSES):
        print(
            f"{class_name}: {counts[index]} images"
        )

        if counts[index] < N_SPLITS:
            raise ValueError(
                f"{class_name} has fewer than "
                f"{N_SPLITS} images."
            )

    # ==============================================
    # 4. CALCULATE SHA-256 IMAGE GROUPS
    # ==============================================

    print("\nCalculating SHA-256 image hashes...")

    groups = []

    for i, image_path in enumerate(paths):

        path = Path(image_path)

        if not path.is_file():
            raise FileNotFoundError(path)

        digest = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        groups.append(digest)

        if (i + 1) % 5000 == 0:
            print(f"Processed {i + 1}/{len(paths)}")

    groups = np.array(groups)
        # Check unique image groups available for each class
    class_groups = defaultdict(set)

    for group, label in zip(groups, labels):
        class_groups[int(label)].add(group)

    for index, class_name in enumerate(CLASSES):
        unique_count = len(class_groups[index])

        print(
            f"{class_name}: {unique_count} unique groups"
        )

        if unique_count < N_SPLITS:
            raise ValueError(
                f"{class_name} has only {unique_count} "
                f"unique image groups. Cannot safely use "
                f"{N_SPLITS} folds."
            )

    # ==============================================
    # 5. CHECK DUPLICATE LABEL CONFLICTS
    # ==============================================

    group_labels = defaultdict(set)

    for group, label in zip(groups, labels):
        group_labels[group].add(int(label))

    conflicting_groups = [
        group for group, values in group_labels.items()
        if len(values) > 1
    ]

    if conflicting_groups:
        raise ValueError(
            f"{len(conflicting_groups)} duplicate groups "
            "have conflicting class labels."
        )

    unique_groups = len(set(groups))

    print("\nUnique image groups:", unique_groups)
    print("Duplicate-linked images:", len(paths) - unique_groups)

    # ==============================================
    # 6. GENERATE GROUP-AWARE SPLIT
    # ==============================================

    print("\nGenerating V4 split...")

    splitter = StratifiedGroupKFold(
        n_splits=N_SPLITS,
        shuffle=True,
        random_state=SEED
    )

    fold_indices = []

    dummy_x = np.zeros(len(paths))

    for _, fold_index in splitter.split(
        dummy_x,
        labels,
        groups
    ):
        fold_indices.append(fold_index)

    train_indices = np.concatenate(
        fold_indices[:14]
    )

    validation_indices = np.concatenate(
        fold_indices[14:17]
    )

    test_indices = np.concatenate(
        fold_indices[17:20]
    )
        # Verify every class is present in all splits
    for split_name, indices in [
        ("Training", train_indices),
        ("Validation", validation_indices),
        ("Testing", test_indices)
    ]:
        split_counts = Counter(labels[indices])

        missing = [
            CLASSES[index]
            for index in range(len(CLASSES))
            if split_counts[index] == 0
        ]

        if missing:
            raise ValueError(
                f"{split_name} is missing classes: {missing}"
            )

    # ==============================================
    # 7. VERIFY SPLIT INTEGRITY
    # ==============================================

    split_groups = {
        "train": set(groups[train_indices]),
        "validation": set(groups[validation_indices]),
        "test": set(groups[test_indices])
    }

    if split_groups["train"] & split_groups["validation"]:
        raise ValueError("Train/validation duplicate leakage.")

    if split_groups["train"] & split_groups["test"]:
        raise ValueError("Train/test duplicate leakage.")

    if split_groups["validation"] & split_groups["test"]:
        raise ValueError("Validation/test duplicate leakage.")

    all_indices = np.concatenate([
        train_indices,
        validation_indices,
        test_indices
    ])

    if len(all_indices) != len(paths):
        raise ValueError("Incorrect total split size.")

    if len(set(all_indices.tolist())) != len(paths):
        raise ValueError("Duplicate split indices found.")

    # ==============================================
    # 8. SAVE V4 SPLIT
    # ==============================================

    split_data = {
        "seed": SEED,
        "method": "StratifiedGroupKFold_SHA256",
        "folds": N_SPLITS,
        "train_indices": sorted(
            train_indices.tolist()
        ),
        "validation_indices": sorted(
            validation_indices.tolist()
        ),
        "test_indices": sorted(
            test_indices.tolist()
        ),
        "dataset_size": len(paths),
        "class_names": CLASSES,
        "image_paths": paths
    }

    with open(
        OUTPUT_SPLIT,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            split_data,
            file,
            indent=4
        )

    # ==============================================
    # 9. SUMMARY
    # ==============================================

    print("\nV4 SPLIT CREATED SUCCESSFULLY")
    print("--------------------------------")

    for name, indices in [
        ("Training", train_indices),
        ("Validation", validation_indices),
        ("Testing", test_indices)
    ]:

        print(f"\n{name}: {len(indices)} images")

        split_counts = Counter(labels[indices])

        for index, class_name in enumerate(CLASSES):
            print(
                f"  {class_name}: "
                f"{split_counts[index]}"
            )

    print("\nDuplicate-group leakage: 0")
    print("Saved:", OUTPUT_SPLIT)


if __name__ == "__main__":
    main()
