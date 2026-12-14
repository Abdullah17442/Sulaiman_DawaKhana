"""Routes independent prediction inputs to their model modules."""

from pathlib import Path

from PIL import Image

from backend.models.image_model import ImagePredictionModel
from backend.models.text_model import TextPredictionModel


class AIModelRouter:
    def __init__(
        self,
        text_model: TextPredictionModel | None = None,
        image_model: ImagePredictionModel | None = None,
    ) -> None:
        self.text_model = text_model or TextPredictionModel()
        self.image_model = image_model or ImagePredictionModel()

    def predict_text(self, features: dict) -> tuple[str, float]:
        return self.text_model.predict(features)

    def predict_image(self, image: Image.Image) -> tuple[str, float]:
        return self.image_model.predict(image)
