
from pathlib import Path

import torch
import torch.nn as nn

from torchvision import models, transforms
from PIL import Image, ImageStat

from app.dto.types import PredictionItemDTO
from app.ml.image_validator import ImageValidator


class IndianLeafModel:

    MODEL_NAME = "Indian-Leaf-MobileNetV2"
    MODEL_VERSION = "1.0.0"
    INPUT_SIZE = 224
    TOP_K = 3
    NUM_CLASSES = 21

    def __init__(self):

        project_root = Path(__file__).resolve().parents[2]

        self.model_dir = project_root / "models"

        self.model_path = (
            self.model_dir / "indian_leaf_mobilenetv2_best.pth"
        )

        self.profile_path = (
            self.model_dir / "indian_leaf_validator_profiles.pth"
        )

        if not self.model_path.is_file():
            raise FileNotFoundError(
                f"Indian Leaf model not found: {self.model_path}"
            )

        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.checkpoint = torch.load(
            self.model_path,
            map_location=self.device,
            weights_only=True,
        )

        self.class_names = self._load_classes()

        self.model = self._load_model()

        self.transform = self._build_transform()

        # Validate every uploaded image before classification.
        self.validator = ImageValidator(
            model=self.model,
            device=self.device,
            profile_path=self.profile_path,
            class_names=self.class_names,
        )

        print("Indian Leaf model loaded successfully.")
        print("Classes:", len(self.class_names))
        print("Device:", self.device)

    def _load_classes(self) -> list[str]:

        classes = self.checkpoint.get("class_names")

        if not isinstance(classes, list):
            raise ValueError(
                "Invalid class names in model checkpoint."
            )

        if len(classes) != self.NUM_CLASSES:
            raise ValueError(
                f"Expected {self.NUM_CLASSES} classes, "
                f"got {len(classes)}."
            )

        if len(classes) != len(set(classes)):
            raise ValueError("Duplicate class names found.")

        expected_species = {
            "Guava",
            "Hibiscus",
            "Mango",
            "Marigold",
            "Rose",
        }

        actual_species = {
            name.split("___", 1)[0]
            for name in classes
            if "___" in name
        }

        if actual_species != expected_species:
            raise ValueError(
                "Model classes do not match the five supported species."
            )

        return classes

    def _load_model(self):

        model = models.mobilenet_v2(weights=None)

        model.classifier[1] = nn.Linear(
            model.last_channel,
            len(self.class_names),
        )

        model.load_state_dict(
            self.checkpoint["model_state_dict"]
        )

        model.to(self.device)
        model.eval()

        return model

    def _build_transform(self):

        return transforms.Compose([
            transforms.Resize(
                (self.INPUT_SIZE, self.INPUT_SIZE)
            ),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

    def _validate_image(self, image: Image.Image) -> None:

        if image.width < 64 or image.height < 64:
            raise ValueError(
                "Image resolution is too small."
            )

        if image.width * image.height < 4096:
            raise ValueError(
                "Image contains too few pixels."
            )

        image_rgb = image.convert("RGB")

        statistics = ImageStat.Stat(image_rgb)

        if max(statistics.stddev) < 5:
            raise ValueError(
                "Image has insufficient visual variation."
            )

    @torch.inference_mode()
    def predict(self, image: Image.Image) -> list[PredictionItemDTO]:

        if not isinstance(image, Image.Image):
            raise TypeError("Expected a PIL Image.")

        image = image.convert("RGB")

        self._validate_image(image)

        image_tensor = (
            self.transform(image)
            .unsqueeze(0)
            .to(self.device)
        )

        # STAGE 1: Reject images outside supported leaf profiles.
        self.validator.validate(image_tensor)

        # STAGE 2: Existing 21-class disease prediction.
        outputs = self.model(image_tensor)

        probabilities = torch.softmax(outputs, dim=1)

        if not torch.isfinite(probabilities).all().item():
            raise RuntimeError(
                "Invalid prediction probabilities."
            )

        top_values, top_indices = torch.topk(
            probabilities[0],
            k=min(self.TOP_K, len(self.class_names)),
        )

        return [
            PredictionItemDTO(
                mlClassLabel=self.class_names[index],
                confidenceScore=round(score, 4),
            )
            for score, index in zip(
                top_values.tolist(),
                top_indices.tolist(),
            )
        ]
