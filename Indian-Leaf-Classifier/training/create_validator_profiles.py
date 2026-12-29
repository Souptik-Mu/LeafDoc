
from pathlib import Path

import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT.parent / "dataset"

MODEL_PATH = ROOT / "models" / "indian_leaf_mobilenetv2_best.pth"
TRAIN_CSV = ROOT / "reports" / "train_manifest.csv"
VAL_CSV = ROOT / "reports" / "validation_manifest.csv"

OUTPUT_PATH = ROOT / "models" / "indian_leaf_validator_profiles.pth"

IMAGE_SIZE = 224
BATCH_SIZE = 16
NUM_WORKERS = 0
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ProfileDataset(Dataset):

    def __init__(self, csv_path, class_names):
        self.df = pd.read_csv(csv_path)
        self.class_names = class_names

        self.class_to_idx = {
            name: index
            for index, name in enumerate(class_names)
        }

        self.transform = transforms.Compose([
            transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

        self.samples = []

        for _, row in self.df.iterrows():
            label = (
                str(row["species"]) + "___" +
                str(row["class_label"])
            )

            if label not in self.class_to_idx:
                raise ValueError(
                    f"Unknown class in manifest: {label}"
                )

            image_path = DATA_ROOT / str(row["file"])

            if not image_path.is_file():
                raise FileNotFoundError(
                    f"Dataset image missing: {image_path}"
                )

            self.samples.append(
                (image_path, self.class_to_idx[label])
            )

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        path, label = self.samples[index]

        with Image.open(path) as image:
            image = image.convert("RGB")
            tensor = self.transform(image)

        return tensor, label


def extract_features(model, images):
    features = model.features(images)
    features = F.adaptive_avg_pool2d(features, 1)
    features = torch.flatten(features, 1)
    features = F.normalize(features, p=2, dim=1)
    return features


def main():

    for path in [MODEL_PATH, TRAIN_CSV, VAL_CSV]:
        if not path.is_file():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=True,
    )

    class_names = checkpoint["class_names"]

    if len(class_names) != 21:
        raise ValueError(
            f"Expected 21 classes, found {len(class_names)}"
        )

    if len(set(class_names)) != 21:
        raise ValueError("Duplicate class names in checkpoint")

    train_dataset = ProfileDataset(
        TRAIN_CSV,
        class_names,
    )

    val_dataset = ProfileDataset(
        VAL_CSV,
        class_names,
    )

    if not train_dataset or not val_dataset:
        raise ValueError("Training or validation dataset is empty")

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=NUM_WORKERS,
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=NUM_WORKERS,
    )

    model = models.mobilenet_v2(weights=None)

    model.classifier[1] = nn.Linear(
        model.last_channel,
        len(class_names),
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.to(DEVICE)
    model.eval()

    number_of_classes = len(class_names)
    feature_size = model.last_channel

    sums = torch.zeros(
        number_of_classes,
        feature_size,
        device=DEVICE,
    )

    counts = torch.zeros(
        number_of_classes,
        device=DEVICE,
    )

    print("Pass 1/3: creating supported-leaf feature profiles...")

    with torch.inference_mode():
        for images, labels in train_loader:
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            features = extract_features(model, images)

            sums.index_add_(0, labels, features)

            counts.index_add_(
                0,
                labels,
                torch.ones_like(labels, dtype=torch.float32),
            )

    if (counts == 0).any().item():
        raise ValueError("At least one class has no training images")

    centers = F.normalize(
        sums / counts.unsqueeze(1),
        p=2,
        dim=1,
    )

    # --------------------------------------------------------
    # CALIBRATE THRESHOLDS USING VALIDATION IMAGES
    # --------------------------------------------------------

    distances_by_class = [
        [] for _ in range(number_of_classes)
    ]

    print("Pass 2/3: calibrating validation distances...")

    with torch.inference_mode():
        for images, labels in val_loader:
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            features = extract_features(model, images)

            similarities = (
                features * centers[labels]
            ).sum(dim=1)

            distances = 1.0 - similarities

            for class_index in labels.unique().tolist():
                mask = labels == class_index

                distances_by_class[class_index].append(
                    distances[mask].cpu()
                )

    thresholds = []

    print("Pass 3/3: calculating class thresholds...")

    for index, batches in enumerate(distances_by_class):

        if not batches:
            raise ValueError(
                f"No validation images for {class_names[index]}"
            )

        values = torch.cat(batches)

        # Conservative initial calibration from genuine
        # supported validation samples.
        threshold = torch.quantile(values, 0.995)

        if not torch.isfinite(threshold).item():
            raise ValueError(
                f"Invalid threshold for {class_names[index]}"
            )

        thresholds.append(threshold)

        print(
            f"{class_names[index]}: "
            f"train={int(counts[index].item())}, "
            f"validation={len(values)}, "
            f"threshold={threshold.item():.5f}"
        )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    torch.save(
        {
            "centers": centers.cpu(),
            "thresholds": torch.stack(thresholds),
            "class_names": class_names,
            "model_name": checkpoint["model_name"],
            "model_version": checkpoint["model_version"],
        },
        OUTPUT_PATH,
    )

    print("\nValidator profiles created successfully.")
    print("Saved:", OUTPUT_PATH)
    print("Classes:", len(class_names))
    print("Device:", DEVICE)


if __name__ == "__main__":
    main()
