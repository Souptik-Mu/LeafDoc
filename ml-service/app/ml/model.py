
import json
from pathlib import Path

import torch
import torch.nn as nn
from torchvision import models, transforms  # type: ignore
from PIL import Image, ImageStat

from dto.types import PredictionItemDTO
from ml.image_validator import ImageValidator

class PlantDiseaseModel:
    MODEL_NAME = "LeafDoc-MobileNetV2"
    MODEL_VERSION = "3.0.0"
    INPUT_SIZE = 224

    def __init__(self):
        project_root = Path(__file__).resolve().parents[2]
        model_dir = project_root / "models"

        self.model_path = model_dir / "plant_disease_model_v3.pth"
        self.classes_path = model_dir / "class_names_v3.json"

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"V3 model not found: {self.model_path}"
            )

        if not self.classes_path.exists():
            raise FileNotFoundError(
                f"V3 class names not found: {self.classes_path}"
            )

        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.class_names = self._load_classes()
        self.model = self._load_model()
        self.transform = self._build_transform()
        self.validator = ImageValidator(
           model=self.model,
           device=self.device,
           profile_path=model_dir / "validator_profiles_v1.pth",
        )
    def _load_classes(self) -> list[str]:
        with open(self.classes_path, "r", encoding="utf-8") as file:
            classes = json.load(file)

        if not isinstance(classes, list) or not classes:
            raise ValueError("Invalid model class names")

        return classes

    def _load_model(self):
        model = models.mobilenet_v2(weights=None)

        model.classifier[1] = nn.Linear(
            model.last_channel,
            len(self.class_names),
        )

        state = torch.load(
            self.model_path,
            map_location=self.device,
            weights_only=True,
        )

        model.load_state_dict(state)
        model.to(self.device)
        model.eval()

        return model

    def _build_transform(self):
        return transforms.Compose([
            transforms.Resize((self.INPUT_SIZE, self.INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

    def _validate_image(self, image: Image.Image) -> None:
        if image.width < 64 or image.height < 64:
            raise ValueError("Image resolution is too small")

        if image.width * image.height < 4096:
            raise ValueError("Image contains too few pixels")

        image_rgb = image.convert("RGB")
        statistics = ImageStat.Stat(image_rgb)

        if max(statistics.stddev) < 5:
            raise ValueError("Image has insufficient visual variation")

   
    @torch.inference_mode()
    def predict(self, image: Image.Image) -> list[PredictionItemDTO]:
        image = image.convert("RGB")

        self._validate_image(image)

        image_tensor = (
            self.transform(image)
            .unsqueeze(0)
            .to(self.device)
        )

        # Validate the image before disease prediction
        self.validator.validate(image_tensor)

        # Existing V3 disease prediction
        outputs = self.model(image_tensor)
        probabilities = torch.softmax(outputs, dim=1)

        if not torch.isfinite(probabilities).all().item():
            raise RuntimeError("Invalid prediction probabilities")

        top_values, top_indices = torch.topk(
            probabilities[0],
            k=min(3, len(self.class_names)),
        )

        scores = top_values.tolist()
        indices = top_indices.tolist()

        return [
            PredictionItemDTO(
                mlClassLabel=self.class_names[index],
                confidenceScore=round(score, 4),
            )
            for score, index in zip(scores, indices)
        ]
