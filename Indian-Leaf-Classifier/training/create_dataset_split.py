
import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "reports" / "training_dataset_manifest.csv"
OUTPUT_DIR = ROOT / "reports"

SEED = 42
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15


def main():
    if abs(TRAIN_RATIO + VAL_RATIO + TEST_RATIO - 1.0) > 1e-9:
        raise ValueError("Split ratios must total 1.0")

    df = pd.read_csv(MANIFEST_PATH)

    required = {"file", "species", "class_label", "sha256"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing manifest columns: {sorted(missing)}")

    if df.empty:
        raise ValueError("Training manifest is empty")

    df["model_label"] = (
        df["species"].astype(str) + "___" +
        df["class_label"].astype(str)
    )

    if df["sha256"].isna().any():
        raise ValueError("Missing SHA-256 values found")

    if df["file"].duplicated().any():
        raise ValueError("Duplicate file paths found in manifest")

    class_counts = df["model_label"].value_counts()

    if len(class_counts) != 21:
        raise ValueError(
            f"Expected 21 classes, found {len(class_counts)}"
        )

    if class_counts.min() < 3:
        raise ValueError(
            "Every class needs at least 3 images for this split"
        )

    print("Dataset images:", len(df))
    print("Unique classes:", len(class_counts))
    print("Smallest class:", class_counts.min())
    print("Largest class:", class_counts.max())

        # First split: approximately 70% train, 30% temporary.
    first_split = StratifiedGroupKFold(
        n_splits=10,
        shuffle=True,
        random_state=SEED
    )

    train_indices = []
    temp_indices = []

    for fold_number, (fold_train_idx, fold_temp_idx) in enumerate(
        first_split.split(
            df,
            y=df["model_label"],
            groups=df["sha256"]
        )
    ):
        if fold_number < 3:
            temp_indices.extend(fold_temp_idx)
        else:
            train_indices.extend(fold_temp_idx)

    train_df = df.iloc[train_indices].copy()
    temp_df = df.iloc[temp_indices].copy()

    # Split temporary data approximately equally:
    # 15% validation and 15% test.
    second_split = StratifiedGroupKFold(
        n_splits=2,
        shuffle=True,
        random_state=SEED
    )

    val_idx, test_idx = next(
        second_split.split(
            temp_df,
            y=temp_df["model_label"],
            groups=temp_df["sha256"]
        )
    )

    val_df = temp_df.iloc[val_idx].copy()
    test_df = temp_df.iloc[test_idx].copy()

    splits = {
        "train": train_df,
        "validation": val_df,
        "test": test_df
    }

    # Verify no SHA-256 group crosses splits.
    for name_a, data_a in splits.items():
        for name_b, data_b in splits.items():
            if name_a >= name_b:
                continue

            overlap = set(data_a["sha256"]) & set(data_b["sha256"])

            if overlap:
                raise RuntimeError(
                    f"SHA-256 leakage between {name_a} and {name_b}: "
                    f"{len(overlap)} groups"
                )

    expected_classes = set(df["model_label"])

    distribution = []

    for split_name, split_df in splits.items():
        actual_classes = set(split_df["model_label"])

        missing_classes = expected_classes - actual_classes

        if missing_classes:
            raise RuntimeError(
                f"{split_name} is missing classes: "
                f"{sorted(missing_classes)}"
            )

        counts = split_df["model_label"].value_counts()

        for label in sorted(expected_classes):
            distribution.append({
                "split": split_name,
                "model_label": label,
                "count": int(counts.get(label, 0))
            })

    # Save split manifests.
    for split_name, split_df in splits.items():
        split_df.to_csv(
            OUTPUT_DIR / f"{split_name}_manifest.csv",
            index=False
        )

    pd.DataFrame(distribution).to_csv(
        OUTPUT_DIR / "split_class_distribution.csv",
        index=False
    )

    summary = {
        "seed": SEED,
        "requested_ratios": {
            "train": TRAIN_RATIO,
            "validation": VAL_RATIO,
            "test": TEST_RATIO
        },
        "total_images": len(df),
        "total_classes": len(expected_classes),
        "split_sizes": {
            name: len(data)
            for name, data in splits.items()
        },
        "class_names": sorted(expected_classes),
        "sha256_group_leakage": False
    }

    with open(
        OUTPUT_DIR / "dataset_split_summary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(summary, file, indent=4)

    print("\n========== DATASET SPLIT ==========")

    for name, data in splits.items():
        print(f"{name:12}: {len(data)} images")

    print("\nClass count:", len(expected_classes))
    print("SHA-256 leakage: NONE")
    print("All classes present in all splits.")
    print("\nSaved split manifests and reports.")


if __name__ == "__main__":
    main()
