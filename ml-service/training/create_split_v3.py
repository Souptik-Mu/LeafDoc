
import json
import hashlib
from pathlib import Path
from collections import Counter, defaultdict

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"

SOURCE_SPLIT = MODEL_DIR / "split_indices_v2.json"
OUTPUT_SPLIT = MODEL_DIR / "split_indices_v3.json"

SEED = 42
N_SPLITS = 20


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("Loading existing V2 dataset paths...")

    with open(SOURCE_SPLIT, "r", encoding="utf-8") as file:
        old_data = json.load(file)

    paths = old_data["image_paths"]
    class_names = old_data["class_names"]

    if len(paths) != old_data["dataset_size"]:
        raise ValueError("Dataset size does not match saved paths.")

    class_to_index = {
        name: index for index, name in enumerate(class_names)
    }

    labels = []
    groups = []

    print("Calculating exact image hashes...")

    for i, image_path in enumerate(paths):

        path = Path(image_path)

        if not path.is_file():
            raise FileNotFoundError(path)

        class_name = path.parent.name

        if class_name not in class_to_index:
            raise ValueError(f"Unexpected class: {class_name}")

        labels.append(class_to_index[class_name])

        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        groups.append(digest)

        if (i + 1) % 5000 == 0:
            print(f"Processed {i + 1}/{len(paths)}")

    labels = np.array(labels)
    groups = np.array(groups)

    # --------------------------------------------------
    # CHECK DUPLICATE GROUPS
    # --------------------------------------------------

    group_labels = defaultdict(set)

    for group, label in zip(groups, labels):
        group_labels[group].add(int(label))

    conflicting_groups = [
        group for group, values in group_labels.items()
        if len(values) > 1
    ]

    if conflicting_groups:
        raise ValueError(
            f"{len(conflicting_groups)} identical-image groups "
            "have conflicting class labels. Review these before splitting."
        )

    unique_groups = len(set(groups))

    print("\nDataset images:", len(paths))
    print("Unique image groups:", unique_groups)
    print("Duplicate-linked groups:", len(paths) - unique_groups)

    # --------------------------------------------------
    # GROUP-AWARE STRATIFIED SPLIT
    # --------------------------------------------------

    print("\nGenerating group-aware stratified split...")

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

    train_indices = np.concatenate(fold_indices[:14])
    validation_indices = np.concatenate(fold_indices[14:17])
    test_indices = np.concatenate(fold_indices[17:20])

    # --------------------------------------------------
    # VERIFY SPLIT INTEGRITY
    # --------------------------------------------------

    split_groups = {
        "train": set(groups[train_indices]),
        "validation": set(groups[validation_indices]),
        "test": set(groups[test_indices])
    }

    if split_groups["train"] & split_groups["validation"]:
        raise ValueError("Duplicate group leakage: train/validation")

    if split_groups["train"] & split_groups["test"]:
        raise ValueError("Duplicate group leakage: train/test")

    if split_groups["validation"] & split_groups["test"]:
        raise ValueError("Duplicate group leakage: validation/test")

    all_indices = np.concatenate([
        train_indices,
        validation_indices,
        test_indices
    ])

    if len(all_indices) != len(paths):
        raise ValueError("Incorrect total split size.")

    if len(set(all_indices.tolist())) != len(paths):
        raise ValueError("Some indices are duplicated.")

    # --------------------------------------------------
    # SAVE V3 SPLIT
    # --------------------------------------------------

    split_data = {
        "seed": SEED,
        "method": "StratifiedGroupKFold_SHA256",
        "folds": N_SPLITS,
        "train_indices": sorted(train_indices.tolist()),
        "validation_indices": sorted(validation_indices.tolist()),
        "test_indices": sorted(test_indices.tolist()),
        "dataset_size": len(paths),
        "class_names": class_names,
        "image_paths": paths
    }

    with open(OUTPUT_SPLIT, "w", encoding="utf-8") as file:
        json.dump(split_data, file, indent=4)

    # --------------------------------------------------
    # PRINT SUMMARY
    # --------------------------------------------------

    print("\nV3 SPLIT CREATED SUCCESSFULLY")
    print("--------------------------------")

    splits = {
        "Training": train_indices,
        "Validation": validation_indices,
        "Testing": test_indices
    }

    for name, indices in splits.items():

        counts = Counter(labels[indices])

        print(f"\n{name}: {len(indices)} images")

        for class_index, class_name in enumerate(class_names):
            print(
                f"  {class_name}: {counts[class_index]}"
            )

    print("\nDuplicate-group leakage: 0")
    print("Original V2 split remains unchanged.")
    print("Saved:", OUTPUT_SPLIT)


if __name__ == "__main__":
    main()
