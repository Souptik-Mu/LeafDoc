
from pathlib import Path

import torch
import torch.nn.functional as F


class ImageValidator:

    def __init__(self, model, device, profile_path: Path, class_names):

        self.model = model
        self.device = device
        self.profile_path = Path(profile_path)

        if not self.profile_path.is_file():
            raise FileNotFoundError(
                f"Validator profiles not found: {self.profile_path}. "
                "Run training/create_validator_profiles.py first."
            )

        profiles = torch.load(
            self.profile_path,
            map_location=self.device,
            weights_only=True,
        )

        if profiles.get("class_names") != class_names:
            raise ValueError(
                "Validator profiles do not match the Indian Leaf model classes."
            )

        self.centers = profiles["centers"].float().to(self.device)

        self.thresholds = profiles["thresholds"].float().to(
            self.device
        )

        if self.centers.ndim != 2:
            raise ValueError("Invalid validator centers")

        if self.thresholds.ndim != 1:
            raise ValueError("Invalid validator thresholds")

        if len(self.centers) != len(class_names):
            raise ValueError("Validator class count mismatch")

        if len(self.thresholds) != len(class_names):
            raise ValueError("Validator threshold count mismatch")

        if not torch.isfinite(self.centers).all().item():
            raise ValueError("Invalid validator center values")

        if not torch.isfinite(self.thresholds).all().item():
            raise ValueError("Invalid validator threshold values")

        if (self.thresholds < 0).any().item():
            raise ValueError("Invalid negative validator threshold")

        self.centers = F.normalize(
            self.centers,
            p=2,
            dim=1,
        )

        print("Indian Leaf image validator loaded successfully.")
        print("Validator profiles:", len(class_names))

    @torch.inference_mode()
    def validate(self, image_tensor: torch.Tensor) -> None:

        if image_tensor.ndim != 4 or image_tensor.shape[0] != 1:
            raise ValueError("Invalid image tensor for validation")

        if not torch.isfinite(image_tensor).all().item():
            raise ValueError("Invalid image data")

        features = self.model.features(image_tensor)

        features = F.adaptive_avg_pool2d(features, 1)
        features = torch.flatten(features, 1)

        features = F.normalize(
            features,
            p=2,
            dim=1,
        )

        similarities = torch.mm(
            features,
            self.centers.T,
        )[0]

        distances = 1.0 - similarities

        best_distance, best_class = torch.min(
            distances,
            dim=0,
        )

        allowed_distance = self.thresholds[best_class]

        if not torch.isfinite(best_distance).item():
            raise ValueError("Image validation failed")

        if best_distance.item() > allowed_distance.item():
            raise ValueError(
                "Unsupported image. Please upload a clear leaf "
                "image belonging to Guava, Hibiscus, Mango, "
                "Marigold or Rose."
            )
