import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from torchvision.models import mobilenet_v2


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT.parent / "dataset"
MODEL_PATH = ROOT / "models" / "indian_leaf_mobilenetv2_best.pth"
MANIFEST_PATH = ROOT / "reports" / "test_manifest.csv"
OUTPUT_DIR = ROOT / "evaluation"

BATCH_SIZE = 8
DEVICE = torch.device("cpu")


class TestDataset(Dataset):
    def __init__(self, dataframe, class_names):
        self.data = dataframe.reset_index(drop=True)
        self.class_to_idx = {name: i for i, name in enumerate(class_names)}

        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])

    def __len__(self):
        return len(self.data)

    def __getitem__(self, index):
        row = self.data.iloc[index]
        image_path = DATA_ROOT / row["file"]

        image = Image.open(image_path).convert("RGB")
        image = self.transform(image)

        label = self.class_to_idx[row["model_label"]]

        return image, label, str(row["file"])


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading checkpoint...")
    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=False
    )

    class_names = checkpoint["class_names"]
    num_classes = len(class_names)

    model = mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(
        model.last_channel,
        num_classes
    )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(DEVICE)
    model.eval()

    print("Model:", checkpoint["model_name"])
    print("Version:", checkpoint["model_version"])
    print("Best epoch:", checkpoint["best_epoch"])
    print("Classes:", num_classes)

    df = pd.read_csv(MANIFEST_PATH)

    dataset = TestDataset(df, class_names)
    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    all_predictions = []
    all_labels = []
    all_paths = []
    all_confidences = []

    print("\nStarting test evaluation...")
    print("Test images:", len(dataset))

    with torch.inference_mode():
        for batch_index, (images, labels, paths) in enumerate(loader):
            images = images.to(DEVICE)

            outputs = model(images)
            probabilities = torch.softmax(outputs, dim=1)

            confidences, predictions = probabilities.max(dim=1)

            all_predictions.extend(predictions.cpu().tolist())
            all_labels.extend(labels.tolist())
            all_paths.extend(paths)
            all_confidences.extend(confidences.cpu().tolist())

            processed = min(
                (batch_index + 1) * BATCH_SIZE,
                len(dataset)
            )

            if processed % 100 < BATCH_SIZE or processed == len(dataset):
                print(f"Evaluated {processed}/{len(dataset)} images")

    y_true = np.array(all_labels)
    y_pred = np.array(all_predictions)

    accuracy = float(np.mean(y_true == y_pred))

    confusion = np.zeros(
        (num_classes, num_classes),
        dtype=np.int64
    )

    for actual, predicted in zip(y_true, y_pred):
        confusion[actual, predicted] += 1

    report = []

    for i, class_name in enumerate(class_names):
        tp = int(confusion[i, i])
        support = int(confusion[i, :].sum())
        predicted_count = int(confusion[:, i].sum())

        precision = tp / predicted_count if predicted_count else 0
        recall = tp / support if support else 0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        report.append({
            "class_name": class_name,
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "support": support,
            "correct": tp,
            "incorrect": support - tp
        })

    report_df = pd.DataFrame(report)

    macro_precision = report_df["precision"].mean()
    macro_recall = report_df["recall"].mean()
    macro_f1 = report_df["f1_score"].mean()

    prediction_df = pd.DataFrame({
        "file": all_paths,
        "actual": [class_names[i] for i in y_true],
        "predicted": [class_names[i] for i in y_pred],
        "confidence": all_confidences,
        "correct": y_true == y_pred
    })

    errors_df = prediction_df[
        prediction_df["correct"] == False
    ].copy()

    confusion_df = pd.DataFrame(
        confusion,
        index=class_names,
        columns=class_names
    )

    prediction_df.to_csv(
        OUTPUT_DIR / "test_predictions.csv",
        index=False
    )

    errors_df.to_csv(
        OUTPUT_DIR / "misclassified_images.csv",
        index=False
    )

    report_df.to_csv(
        OUTPUT_DIR / "classification_report.csv",
        index=False
    )

    confusion_df.to_csv(
        OUTPUT_DIR / "confusion_matrix.csv"
    )

    summary = {
        "model": checkpoint["model_name"],
        "model_version": checkpoint["model_version"],
        "best_epoch": checkpoint["best_epoch"],
        "test_images": len(dataset),
        "classes": num_classes,
        "correct": int(np.sum(y_true == y_pred)),
        "incorrect": int(np.sum(y_true != y_pred)),
        "test_accuracy": accuracy,
        "macro_precision": float(macro_precision),
        "macro_recall": float(macro_recall),
        "macro_f1": float(macro_f1)
    }

    with open(
        OUTPUT_DIR / "evaluation_summary.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(summary, f, indent=4)

    print("\n========== TEST EVALUATION COMPLETE ==========")
    print(f"Test images:       {len(dataset)}")
    print(f"Correct:           {summary['correct']}")
    print(f"Incorrect:         {summary['incorrect']}")
    print(f"Test accuracy:     {accuracy:.4%}")
    print(f"Macro precision:   {macro_precision:.4f}")
    print(f"Macro recall:      {macro_recall:.4f}")
    print(f"Macro F1:          {macro_f1:.4f}")

    print("\n========== CLASSIFICATION REPORT ==========")
    print(report_df.to_string(index=False))

    print("\nReports saved in:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
