
from pathlib import Path

import torch
import torch.nn.functional as F


class ImageValidator:
    """
    Open-set validator based on the existing V3 MobileNetV2
    feature extractor.

    Only images sufficiently close to the supported-leaf
    feature profiles will be allowed through.
    """

    def __init__(self, model, device, profile_path: Path):
        self.model = model
        self.device = device
        self.profile_path = Path(profile_path)

        if not self.profile_path.exists():
            raise FileNotFoundError(
                f"Validator profiles not found: {self.profile_path}. "
                "Run the validator profile-generation script first."
            )

        profiles = torch.load(
            self.profile_path,
            map_location=self.device,
            weights_only=True,
        )

        self.centers = F.normalize(
            profiles["centers"].float(),
            p=2,
            dim=1,
        )

        self.thresholds = profiles["thresholds"].float().to(
            self.device
        )

        if self.centers.ndim != 2 or self.thresholds.ndim != 1:
            raise ValueError("Invalid validator profile format")

        if len(self.centers) != len(self.thresholds):
            raise ValueError("Validator profile dimensions do not match")

    @torch.inference_mode()
    def validate(self, image_tensor: torch.Tensor) -> None:
        features = self.model.features(image_tensor)
        features = F.adaptive_avg_pool2d(features, 1)
        features = torch.flatten(features, 1)
        features = F.normalize(features, p=2, dim=1)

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
                "Unsupported image. Please upload a leaf image "
                "from one of the supported crops."
            )
