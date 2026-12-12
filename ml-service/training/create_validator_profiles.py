
from pathlib import Path

import json
import torch
import torch.nn as nn
import torch.nn.functional as F

from torch.utils.data import Dataset, DataLoader
from torchvision import datasets, models, transforms


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

MODEL_DIR = PROJECT_ROOT / "ml-service" / "models"

MODEL_PATH = MODEL_DIR / "plant_disease_model_v3.pth"
CLASSES_PATH = MODEL_DIR / "class_names_v3.json"

OUTPUT_PATH = MODEL_DIR / "validator_profiles_v1.pth"

BATCH_SIZE = 32
INPUT_SIZE = 224


class SupportedLeafDataset(Dataset):
    def __init__(self, image_folder, class_names):
        self.image_folder = image_folder
        self.class_names = class_names

        class_to_profile = {
            name: index
            for index, name in enumerate(class_names)
        }

        self.samples = [
            (path, class_to_profile[image_folder.classes[label]])
            for path, label in image_folder.samples
            if image_folder.classes[label] in class_to_profile
        ]

        self.loader = image_folder.loader
        self.transform = image_folder.transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        path, label = self.samples[index]
        image = self.loader(path)

        if self.transform:
            image = self.transform(image)

        return image, label


def main():
    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Existing dataset not found: {DATASET_DIR}"
        )

    if not MODEL_PATH.exists() or not CLASSES_PATH.exists():
        raise FileNotFoundError(
            "V3 model or class names file is missing."
        )

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    with open(CLASSES_PATH, "r", encoding="utf-8") as file:
        class_names = json.load(file)

    transform = transforms.Compose([
        transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225],
        ),
    ])

    image_folder = datasets.ImageFolder(
        DATASET_DIR,
        transform=transform,
    )

    dataset = SupportedLeafDataset(
        image_folder,
        class_names,
    )

    if not dataset:
        raise ValueError("No supported training images were found.")

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    model = models.mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(
        model.last_channel,
        len(class_names),
    )

    state = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True,
    )

    model.load_state_dict(state)
    model.to(device)
    model.eval()

    number_of_classes = len(class_names)
    feature_size = model.last_channel

    sums = torch.zeros(
        number_of_classes,
        feature_size,
        device=device,
    )

    counts = torch.zeros(
        number_of_classes,
        device=device,
    )

    print("Pass 1/2: calculating supported-leaf profiles...")

    with torch.inference_mode():
        for images, labels in loader:
            images = images.to(device)
            labels = labels.to(device)

            features = model.features(images)
            features = F.adaptive_avg_pool2d(features, 1)
            features = torch.flatten(features, 1)
            features = F.normalize(features, p=2, dim=1)

            sums.index_add_(0, labels, features)
            counts.index_add_(
                0,
                labels,
                torch.ones_like(labels, dtype=torch.float32),
            )

    if (counts == 0).any().item():
        missing = [
            class_names[i]
            for i in range(number_of_classes)
            if counts[i].item() == 0
        ]
        raise ValueError(f"Missing classes in dataset: {missing}")

    centers = F.normalize(
        sums / counts.unsqueeze(1),
        p=2,
        dim=1,
    )

    distances_by_class = [
        [] for _ in range(number_of_classes)
    ]

    print("Pass 2/2: calculating distance thresholds...")

    with torch.inference_mode():
        for images, labels in loader:
            images = images.to(device)
            labels = labels.to(device)

            features = model.features(images)
            features = F.adaptive_avg_pool2d(features, 1)
            features = torch.flatten(features, 1)
            features = F.normalize(features, p=2, dim=1)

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

    for class_index, batches in enumerate(distances_by_class):
        values = torch.cat(batches)

        # Initial in-distribution tolerance.
        threshold = torch.quantile(values, 0.995)

        thresholds.append(threshold)

        print(
            f"{class_names[class_index]}: "
            f"{len(values)} images, "
            f"threshold={threshold.item():.4f}"
        )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    torch.save(
        {
            "centers": centers.cpu(),
            "thresholds": torch.stack(thresholds),
            "class_names": class_names,
        },
        OUTPUT_PATH,
    )

    print("\nValidator profiles created:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
