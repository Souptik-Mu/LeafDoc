import cv2 as cv
import numpy as np
from cv2.typing import MatLike


class ImageProcessor:
    def __init__(self) -> None:
        self.MAX_WIDTH = 4000
        self.MAX_HEIGHT = 4000
        self.MAX_PIXELS = 12_000_000

    def decode(self, data: bytes) -> MatLike:
        if not data:
            raise ValueError("Image is empty")
        encoded = np.frombuffer(data, dtype=np.uint8)
        image: MatLike | None = cv.imdecode(encoded, cv.IMREAD_COLOR)
        if image is None:
            raise ValueError("Invalid or unsupported image")
        height, width = image.shape[:2]
        if (
            width > self.MAX_WIDTH
            or height > self.MAX_HEIGHT
            or width * height > self.MAX_PIXELS
        ):
            raise ValueError("Image dimensions exceed limits")
        return image

    def assess_quality(self, image: MatLike) -> dict:
        """Return simple, actionable photo-quality hints for the diagnosis card."""
        height, width = image.shape[:2]
        small = cv.resize(image, (256, 256))
        gray = cv.cvtColor(small, cv.COLOR_BGR2GRAY)
        brightness = float(gray.mean())
        sharpness = float(cv.Laplacian(gray, cv.CV_64F).var())

        blue, green, red = cv.split(small.astype(np.float32))
        leaf_like = (green > red * 0.9) & (green > blue * 0.9)
        leaf_coverage = float(leaf_like.mean())

        tips: list[str] = []
        if width < 300 or height < 300:
            tips.append("Use a higher-resolution photo of the leaf.")
        if sharpness < 100:
            tips.append("Hold the camera steady so the leaf is in focus.")
        if brightness < 60:
            tips.append("Move to brighter light so the leaf is easier to see.")
        elif brightness > 220:
            tips.append("Avoid glare and direct bright light.")
        if leaf_coverage < 0.05:
            tips.append("Fill more of the frame with a single leaf.")

        rating = "GOOD" if not tips else "FAIR" if len(tips) == 1 else "POOR"
        return {"rating": rating, "tips": tips[:3]}
