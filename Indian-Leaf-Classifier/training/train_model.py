
import copy
import hashlib
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image, ImageFile
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT.parent / "dataset"
REPORT_DIR = ROOT / "reports"
MODEL_DIR = ROOT / "models"

TRAIN_CSV = REPORT_DIR / "train_manifest.csv"
VAL_CSV = REPORT_DIR / "validation_manifest.csv"

SEED = 42
IMAGE_SIZE = 224
BATCH_SIZE = 8
NUM_WORKERS = 0

STAGE1_EPOCHS = 8
STAGE2_EPOCHS = 15
PATIENCE = 100
STAGE1_LR = 0.001
BACKBONE_LR = 0.00001
CLASSIFIER_LR = 0.0001

WEIGHT_DECAY = 0.0001
LABEL_SMOOTHING = 0.05
GRAD_CLIP = 1.0

DEVICE = torch.device("cpu")

MODEL_NAME = "Indian-Leaf-MobileNetV2"
MODEL_VERSION = "1.0.0"

# Continue from a compatible recovery checkpoint if present.
RESUME = True

RECOVERY_FILE = MODEL_DIR / "latest_recovery_checkpoint.pth"
BEST_CHECKPOINT_FILE = MODEL_DIR / "best_model_checkpoint.pth"
FINAL_MODEL_FILE = MODEL_DIR / "indian_leaf_mobilenetv2_best.pth"

ImageFile.LOAD_TRUNCATED_IMAGES = False

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# REPRODUCIBILITY
# ============================================================

def seed_everything(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


seed_everything(SEED)
torch.set_num_threads(10)


def get_rng_state(loader_generator):
    return {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch": torch.get_rng_state(),
        "loader_generator": loader_generator.get_state()
    }


def restore_rng_state(state, loader_generator):
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch"])
    loader_generator.set_state(state["loader_generator"])


# ============================================================
# DATASET
# ============================================================

class LeafDataset(Dataset):

    def __init__(self, csv_path, class_to_idx, training=False):
        self.df = pd.read_csv(csv_path)
        self.class_to_idx = class_to_idx

        if training:
            self.transform = transforms.Compose([
                transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
                transforms.RandomHorizontalFlip(p=0.5),
                transforms.RandomVerticalFlip(p=0.3),
                transforms.RandomRotation(20),
                transforms.ColorJitter(
                    brightness=0.15,
                    contrast=0.15,
                    saturation=0.12
                ),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225]
                )
            ])
        else:
            self.transform = transforms.Compose([
                transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225]
                )
            ])

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):
        row = self.df.iloc[index]
        image_path = DATA_ROOT / row["file"]

        try:
            with Image.open(image_path) as image:
                image = image.convert("RGB")
                tensor = self.transform(image)
        except Exception as exc:
            raise RuntimeError(
                f"Could not load image: {image_path}"
            ) from exc

        label_name = (
            str(row["species"]) + "___" +
            str(row["class_label"])
        )

        label = self.class_to_idx[label_name]
        return tensor, label


# ============================================================
# MODEL
# ============================================================

def create_model(num_classes):
    weights = models.MobileNet_V2_Weights.DEFAULT
    model = models.mobilenet_v2(weights=weights)

    input_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(
        input_features,
        num_classes
    )

    return model


def freeze_backbone(model):
    for parameter in model.features.parameters():
        parameter.requires_grad = False

    for parameter in model.classifier.parameters():
        parameter.requires_grad = True


def unfreeze_last_blocks(model):
    for parameter in model.features.parameters():
        parameter.requires_grad = False

    for block in model.features[-4:]:
        for parameter in block.parameters():
            parameter.requires_grad = True

    for parameter in model.classifier.parameters():
        parameter.requires_grad = True


# ============================================================
# CLASS WEIGHTS
# ============================================================

def calculate_class_weights(train_df, class_names):
    labels = (
        train_df["species"].astype(str) + "___" +
        train_df["class_label"].astype(str)
    )

    counts = labels.value_counts()
    weights = []

    for name in class_names:
        weights.append(
            len(train_df) / (len(class_names) * counts[name])
        )

    weights = torch.tensor(weights, dtype=torch.float32)
    weights = weights / weights.mean()

    return weights


# ============================================================
# EVALUATION
# ============================================================

def evaluate(model, loader, criterion):
    model.eval()

    total_loss = 0.0
    total_correct = 0
    total_samples = 0

    all_predictions = []
    all_labels = []

    with torch.no_grad():
        for images, labels in loader:
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)
            loss = criterion(outputs, labels)

            total_loss += loss.item() * labels.size(0)

            predictions = outputs.argmax(dim=1)

            total_correct += (
                predictions == labels
            ).sum().item()

            total_samples += labels.size(0)

            all_predictions.extend(
                predictions.cpu().tolist()
            )
            all_labels.extend(
                labels.cpu().tolist()
            )

    if total_samples == 0:
        raise RuntimeError("Validation dataset is empty.")

    return {
        "loss": total_loss / total_samples,
        "accuracy": total_correct / total_samples,
        "predictions": all_predictions,
        "labels": all_labels
    }


# ============================================================
# TRAINING
# ============================================================

def train_one_epoch(model, loader, optimizer, criterion):
    model.train()

    # Keep frozen backbone batch-normalization layers stable.
    for module in model.features.modules():
        if isinstance(module, nn.BatchNorm2d):
            if not any(
                parameter.requires_grad
                for parameter in module.parameters()
            ):
                module.eval()

    running_loss = 0.0
    correct = 0
    total = 0

    for images, labels in loader:
        images = images.to(DEVICE)
        labels = labels.to(DEVICE)

        optimizer.zero_grad(set_to_none=True)

        outputs = model(images)
        loss = criterion(outputs, labels)

        loss.backward()

        torch.nn.utils.clip_grad_norm_(
            model.parameters(),
            GRAD_CLIP
        )

        optimizer.step()

        running_loss += loss.item() * labels.size(0)

        predictions = outputs.argmax(dim=1)

        correct += (
            predictions == labels
        ).sum().item()

        total += labels.size(0)

    if total == 0:
        raise RuntimeError("Training dataset is empty.")

    return {
        "loss": running_loss / total,
        "accuracy": correct / total
    }


# ============================================================
# OPTIMIZER
# ============================================================

def create_optimizer(model, stage):
    if stage == 1:
        freeze_backbone(model)

        return torch.optim.AdamW(
            model.classifier.parameters(),
            lr=STAGE1_LR,
            weight_decay=WEIGHT_DECAY
        )

    unfreeze_last_blocks(model)

    return torch.optim.AdamW([
        {
            "params": [
                parameter
                for parameter in model.features.parameters()
                if parameter.requires_grad
            ],
            "lr": BACKBONE_LR
        },
        {
            "params": model.classifier.parameters(),
            "lr": CLASSIFIER_LR
        }
    ], weight_decay=WEIGHT_DECAY)


def stage_for_epoch(epoch):
    return 1 if epoch <= STAGE1_EPOCHS else 2


# ============================================================
# CHECKPOINT UTILITIES
# ============================================================

def atomic_torch_save(data, destination):
    temporary_path = destination.with_suffix(
        destination.suffix + ".tmp"
    )

    torch.save(data, temporary_path)
    temporary_path.replace(destination)


def make_checkpoint(
    model,
    optimizer,
    epoch,
    stage,
    best_val_loss,
    best_epoch,
    best_state,
    epochs_without_improvement,
    class_names,
    history,
    loader_generator
):
    return {
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "epoch": epoch,
        "stage": stage,
        "best_val_loss": best_val_loss,
        "best_epoch": best_epoch,
        "best_state_dict": best_state,
        "epochs_without_improvement": epochs_without_improvement,
        "class_names": class_names,
        "history": history,
        "rng_state": get_rng_state(loader_generator),
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "seed": SEED,
        "image_size": IMAGE_SIZE,
        "batch_size": BATCH_SIZE,
        "stage1_epochs": STAGE1_EPOCHS,
        "stage2_epochs": STAGE2_EPOCHS
    }


def save_checkpoint(checkpoint, destination):
    atomic_torch_save(checkpoint, destination)


def validate_checkpoint(checkpoint, class_names):
    if checkpoint.get("model_name") != MODEL_NAME:
        raise RuntimeError("Checkpoint model name does not match.")

    if checkpoint.get("model_version") != MODEL_VERSION:
        raise RuntimeError("Checkpoint model version does not match.")

    if checkpoint.get("class_names") != class_names:
        raise RuntimeError("Checkpoint classes do not match the current dataset.")

    expected = {
        "seed": SEED,
        "image_size": IMAGE_SIZE,
        "batch_size": BATCH_SIZE,
        "stage1_epochs": STAGE1_EPOCHS,
        "stage2_epochs": STAGE2_EPOCHS
    }

    for key, value in expected.items():
        if checkpoint.get(key) != value:
            raise RuntimeError(
                f"Checkpoint setting mismatch: {key}"
            )


# ============================================================
# MAIN
# ============================================================

def main():
    start_time = time.time()

    train_df = pd.read_csv(TRAIN_CSV)
    val_df = pd.read_csv(VAL_CSV)

    train_df["model_label"] = (
        train_df["species"].astype(str) + "___" +
        train_df["class_label"].astype(str)
    )

    val_df["model_label"] = (
        val_df["species"].astype(str) + "___" +
        val_df["class_label"].astype(str)
    )

    class_names = sorted(train_df["model_label"].unique())

    if len(class_names) != 21:
        raise ValueError(
            f"Expected 21 classes, found {len(class_names)}"
        )

    if set(val_df["model_label"].unique()) != set(class_names):
        raise ValueError("Train/validation class mismatch.")

    class_to_idx = {
        name: index
        for index, name in enumerate(class_names)
    }

    with open(
        MODEL_DIR / "class_names.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(class_names, file, indent=4)

    train_dataset = LeafDataset(
        TRAIN_CSV,
        class_to_idx,
        training=True
    )

    val_dataset = LeafDataset(
        VAL_CSV,
        class_to_idx,
        training=False
    )

    loader_generator = torch.Generator()
    loader_generator.manual_seed(SEED)

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=NUM_WORKERS,
        pin_memory=False,
        generator=loader_generator
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=NUM_WORKERS,
        pin_memory=False
    )

    print("Loading pretrained MobileNetV2...")
    model = create_model(len(class_names)).to(DEVICE)

    class_weights = calculate_class_weights(
        train_df,
        class_names
    ).to(DEVICE)

    criterion = nn.CrossEntropyLoss(
        weight=class_weights,
        label_smoothing=LABEL_SMOOTHING
    )

    history = []
    best_val_loss = float("inf")
    best_state = None
    best_epoch = 0
    epochs_without_improvement = 0
    start_epoch = 1
    saved_stage = None
    saved_optimizer_state = None

    # --------------------------------------------------------
    # RESTORE CHECKPOINT IF AVAILABLE
    # --------------------------------------------------------

    if RESUME and RECOVERY_FILE.exists():
        print("\nRecovery checkpoint found.")
        print("Loading previous training state...")

        checkpoint = torch.load(
            RECOVERY_FILE,
            map_location=DEVICE,
            weights_only=False
        )

        validate_checkpoint(checkpoint, class_names)

        model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        history = checkpoint["history"]
        best_val_loss = checkpoint["best_val_loss"]
        best_epoch = checkpoint["best_epoch"]
        best_state = checkpoint["best_state_dict"]
        epochs_without_improvement = checkpoint[
            "epochs_without_improvement"
        ]

        completed_epoch = checkpoint["epoch"]
        start_epoch = completed_epoch + 1
        saved_stage = checkpoint["stage"]
        saved_optimizer_state = checkpoint[
            "optimizer_state_dict"
        ]

        restore_rng_state(
            checkpoint["rng_state"],
            loader_generator
        )

        print("Recovered after epoch:", completed_epoch)
        print("Next epoch:", start_epoch)

    else:
        print("\nStarting a new training run.")

    total_epochs = STAGE1_EPOCHS + STAGE2_EPOCHS

    if start_epoch > total_epochs:
        print("All training epochs are already complete.")
        if best_state is None:
            raise RuntimeError("Completed checkpoint has no best model.")
        model.load_state_dict(best_state)

    else:
        # ----------------------------------------------------
        # TRAINING LOOP
        # ----------------------------------------------------

        optimizer = None
        active_stage = None

        for epoch in range(start_epoch, total_epochs + 1):
            stage = stage_for_epoch(epoch)

            if stage != active_stage:
                print(f"\n========== STAGE {stage} ==========")

                optimizer = create_optimizer(model, stage)
                active_stage = stage

                # Load optimizer state only when resuming
                # within the same training stage.
                if (
                    epoch == start_epoch
                    and saved_optimizer_state is not None
                    and saved_stage == stage
                ):
                    optimizer.load_state_dict(
                        saved_optimizer_state
                    )
                    print("Optimizer state restored.")

                # Stage 2 gets its own early-stopping counter.
                if stage == 2 and epoch == STAGE1_EPOCHS + 1:
                    epochs_without_improvement = 0

            epoch_start = time.time()

            train_metrics = train_one_epoch(
                model,
                train_loader,
                optimizer,
                criterion
            )

            val_metrics = evaluate(
                model,
                val_loader,
                criterion
            )

            elapsed = time.time() - epoch_start

            record = {
                "epoch": epoch,
                "stage": f"Stage {stage}",
                "train_loss": train_metrics["loss"],
                "train_accuracy": train_metrics["accuracy"],
                "val_loss": val_metrics["loss"],
                "val_accuracy": val_metrics["accuracy"],
                "epoch_seconds": elapsed
            }

            history.append(record)

            print(
                f"Stage {stage} | Epoch {epoch}/{total_epochs} | "
                f"Train Loss: {train_metrics['loss']:.4f} | "
                f"Train Acc: {train_metrics['accuracy']:.4f} | "
                f"Val Loss: {val_metrics['loss']:.4f} | "
                f"Val Acc: {val_metrics['accuracy']:.4f} | "
                f"Time: {elapsed:.1f}s"
            )

            if val_metrics["loss"] < best_val_loss:
                best_val_loss = val_metrics["loss"]
                best_epoch = epoch
                best_state = copy.deepcopy(model.state_dict())
                epochs_without_improvement = 0

                atomic_torch_save({
                    "model_state_dict": best_state,
                    "class_names": class_names,
                    "model_name": MODEL_NAME,
                    "model_version": MODEL_VERSION,
                    "best_epoch": best_epoch,
                    "best_validation_loss": best_val_loss
                }, BEST_CHECKPOINT_FILE)

                print("New best model checkpoint saved.")

            elif stage == 2:
                epochs_without_improvement += 1

            recovery_checkpoint = make_checkpoint(
                model=model,
                optimizer=optimizer,
                epoch=epoch,
                stage=stage,
                best_val_loss=best_val_loss,
                best_epoch=best_epoch,
                best_state=best_state,
                epochs_without_improvement=epochs_without_improvement,
                class_names=class_names,
                history=history,
                loader_generator=loader_generator
            )

            save_checkpoint(
                recovery_checkpoint,
                RECOVERY_FILE
            )

            pd.DataFrame(history).to_csv(
                REPORT_DIR / "training_history.csv",
                index=False
            )

            print("Recovery checkpoint saved.")

            if (
                stage == 2
                and epochs_without_improvement >= PATIENCE
            ):
                print("Early stopping triggered.")
                break

        if best_state is None:
            raise RuntimeError(
                "No valid best model checkpoint was created."
            )

        model.load_state_dict(best_state)

    # --------------------------------------------------------
    # FINAL MODEL
    # --------------------------------------------------------

    if best_state is None:
        raise RuntimeError("Best model state is missing.")

    model.load_state_dict(best_state)

    atomic_torch_save({
        "model_state_dict": model.state_dict(),
        "class_names": class_names,
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "architecture": "MobileNetV2",
        "input_size": IMAGE_SIZE,
        "best_epoch": best_epoch,
        "best_validation_loss": best_val_loss
    }, FINAL_MODEL_FILE)

    metadata = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "architecture": "MobileNetV2",
        "input_size": IMAGE_SIZE,
        "num_classes": len(class_names),
        "class_names": class_names,
        "best_epoch": best_epoch,
        "best_validation_loss": best_val_loss,
        "training_images": len(train_dataset),
        "validation_images": len(val_dataset),
        "device": str(DEVICE),
        "seed": SEED,
        "stage1_epochs_configured": STAGE1_EPOCHS,
        "stage2_epochs_configured": STAGE2_EPOCHS,
        "epochs_completed": len(history),
        "batch_size": BATCH_SIZE
    }

    with open(
        MODEL_DIR / "model_metadata.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(metadata, file, indent=4)

    print("\n========== TRAINING COMPLETE ==========")
    print("Best epoch:", best_epoch)
    print("Best validation loss:", best_val_loss)
    print("Epochs completed:", len(history))
    print(
        "Total time:",
        round(time.time() - start_time, 2),
        "seconds"
    )
    print("Final model:", FINAL_MODEL_FILE)


if __name__ == "__main__":
    main()

